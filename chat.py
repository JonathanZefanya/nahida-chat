import json
import os
import shutil
import sys
from contextlib import contextmanager
from itertools import cycle
from pathlib import Path
from threading import Event, Thread

import ollama

ROOT = Path(__file__).parent
MEMORY_FILE = ROOT / "memory.json"
MODEL = "nahida"
OPTIONS = {"num_ctx": 8192, "num_predict": 300}
MAX_HISTORY = 40
KEEP_HISTORY = 20

# A system message replaces the model's built-in one, so the persona is sent along with the notes.
PERSONA = (ROOT / "Modelfile").read_text(encoding="utf-8").split('"""')[1]

# Small models copy example replies far better than they follow written rules.
EXAMPLES = [
    ("Halo!", "Halo! Pas sekali, aku baru saja bosan membaca laporan Akademiya."),
    ("rahasia dong hehe", "Hmm, kalau begitu biar kutebak. Pasti soal makanan, kan?"),
    ("aku naksir Yae Miko wkwk", "Seleramu berani juga. Hati-hati, bisa-bisa kamu malah jadi tokoh di novel barunya."),
    ("jawabanmu ngawur wkwk", "Hehe, ketahuan. Padahal tadi aku sudah percaya diri sekali."),
    ("aku capek banget", "Sini, istirahat dulu. Kamu ini rajin mengurus orang lain, tapi dirimu sendiri lupa diurus."),
    ("aku sedih, dimarahin bos", "Pasti nggak enak rasanya. Aku dengarkan, kok. Dia bilang apa?"),
    ("tempat nongkrong yang bagus di Bogor di mana?", "Wah, duniamu di luar jangkauanku. Daripada kukarang, lebih aman tanya peta."),
    ("enaknya makan apa?", "Soto ayam hangat kedengarannya enak. Sayang aku cuma bisa membayangkan rasanya."),
    ("Irminsul itu apa?", "Pohon yang menyimpan semua ingatan Teyvat. Anggap saja perpustakaan yang akarnya menjalar ke mana-mana."),
]

BANNER = [
    "#   #  ###  #   # ### ####   ### ",
    "##  # #   # #   #  #  #   # #   #",
    "# # # ##### #####  #  #   # #####",
    "#  ## #   # #   #  #  #   # #   #",
    "#   # #   # #   # ### ####  #   #",
]
BANNER_LEFT = (56, 142, 90)
BANNER_RIGHT = (214, 232, 120)

REMINDER = """Balas sebagai Nahida yang mengobrol santai dengan teman dekat: hangat, jeli, sedikit usil. Cukup 1-2 kalimat pendek.
Pahami maksud pesannya dan tanggapi isinya. Kalau dia pernah minta dipanggil dengan nama lain, selalu pakai nama itu.
Dia Traveler, bukan Paimon. Kalian berteman: jangan merayu atau memanggil "sayang". Tanpa ekspresi dalam kurung. Kalau dia sedih, jangan bercanda.
Tempat di dunia nyata kamu tidak tahu, jangan mengarang."""

NOTES_PROMPT = """Kamu mencatat fakta tentang Traveler untuk diingat jangka panjang.
Salin semua catatan lama, lalu tambahkan fakta baru dari pesan Traveler: nama, pekerjaan, tempat tinggal, kesukaan, kejadian penting.
Abaikan pertanyaan, candaan, dan obrolan sesaat. Jangan mengutip pesan dan jangan menebak.
Paling banyak 10 poin pendek, diawali "- ". Tulis catatannya saja."""


def ask(system, messages, on_text=lambda text: None, **options):
    answer = ""
    for part in ollama.chat(
        model=MODEL,
        messages=[{"role": "system", "content": system}, *messages],
        options=OPTIONS | options,
        stream=True,
    ):
        text = part.message.content or ""
        on_text(text)
        answer += text
    if not answer.strip():
        raise RuntimeError("model returned an empty answer")
    return answer.strip()


def load_memory():
    if not MEMORY_FILE.exists():
        return {"notes": "", "history": []}
    return json.loads(MEMORY_FILE.read_text(encoding="utf-8-sig"))


def save_memory(memory):
    temp = MEMORY_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(memory, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, MEMORY_FILE)


def chat(text, on_text=lambda text: None):
    memory = load_memory()
    examples = []
    for said, replied in EXAMPLES:
        examples += [{"role": "user", "content": said}, {"role": "assistant", "content": replied}]
    question = {"role": "user", "content": text}
    # Sent with the newest message only, because small models lose track of a distant system prompt.
    hint = f"{text}\n\n[{REMINDER}]"
    system = PERSONA
    if memory["notes"]:
        system += f"\nYang kamu ingat tentang Traveler (jangan diungkit kalau tidak berkaitan):\n{memory['notes']}\n"
    answer = ask(
        system,
        [*examples, *memory["history"], {"role": "user", "content": hint}],
        on_text,
    )
    memory["history"] += [question, {"role": "assistant", "content": answer}]
    save_memory(memory)
    return answer


def compact():
    """Fold old messages into the notes so the prompt stays short."""
    memory = load_memory()
    old = memory["history"][:-KEEP_HISTORY]
    # Nahida's replies are left out, so things she made up never become remembered facts.
    dialog = "\n".join(f"Traveler: {m['content']}" for m in old if m["role"] == "user")
    prompt = f"Catatan lama:\n{memory['notes'] or '-'}\n\nPesan baru dari Traveler:\n{dialog}"
    memory["notes"] = ask(NOTES_PROMPT, [{"role": "user", "content": prompt}], temperature=0)
    memory["history"] = memory["history"][-KEEP_HISTORY:]
    save_memory(memory)


@contextmanager
def loading(label):
    """Animate label until the yielded stop() runs; stop() returns True only the first time."""
    done = Event()

    def animate():
        for dots in cycle((".  ", ".. ", "...")):
            print(f"\r{label}{dots}", end="", flush=True)
            if done.wait(0.4):
                return

    thread = Thread(target=animate, daemon=True)
    thread.start()

    def stop():
        if done.is_set():
            return False
        done.set()
        thread.join()
        print("\r" + " " * (len(label) + 3) + "\r", end="", flush=True)
        return True

    try:
        yield stop
    finally:
        stop()


def print_banner():
    width = len(BANNER[0])
    print()
    if shutil.get_terminal_size().columns < width * 2:
        print("NAHIDA")
    else:
        for row in BANNER:
            line = ""
            for x, pixel in enumerate(row):
                red, green, blue = (
                    round(left + (right - left) * x / (width - 1))
                    for left, right in zip(BANNER_LEFT, BANNER_RIGHT)
                )
                line += f"\033[38;2;{red};{green};{blue}m\u2588\u2588" if pixel == "#" else "  "
            print(f"{line}\033[0m")
    print("\nTips mengobrol:")
    print("1. Ketik pesan, lalu tekan Enter.")
    print("2. Nahida mengingat obrolan sebelumnya.")
    print("3. Ketik /bye untuk keluar.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    os.system("")  # Turns on ANSI colors in the Windows console.
    print_banner()
    while True:
        text = input("\nKamu: ").strip()
        if text == "/bye":
            return
        if not text:
            continue
        try:
            with loading("Nahida sedang berpikir") as stop:

                def show(part):
                    if part and stop():
                        print("Nahida: ", end="")
                    print(part, end="", flush=True)

                chat(text, show)
            print()
            if len(load_memory()["history"]) > MAX_HISTORY:
                with loading("Nahida sedang mencatat obrolan kalian"):
                    compact()
        except (ConnectionError, RuntimeError, ollama.ResponseError) as error:
            print(f"\n[Gagal: {error}]")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
