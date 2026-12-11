# Nahida Chat

<p align="center">
  <img src="char/nahida.jpg" alt="Nahida smiling in a forest, wearing a flower crown" width="360">
</p>

Chat with Nahida from Genshin Impact in your terminal. She speaks Indonesian, remembers past chats, and runs offline on your own computer without a GPU.

## Requirements

- Windows with PowerShell
- [Git](https://git-scm.com/downloads)
- [Ollama](https://ollama.com/download)
- Python (tested on 3.14)
- 16 GB of RAM recommended
- About 3.4 GB of disk space for the model

## Setup

Do this once, in PowerShell.

1. Install Ollama, then open a new terminal:

   ```powershell
   irm https://ollama.com/install.ps1 | iex
   ```

2. Download this project. Replace `USERNAME` with the GitHub account that hosts it:

   ```powershell
   git clone https://github.com/USERNAME/nahida-chat.git
   cd nahida-chat
   ```

3. Build the Nahida model. The first run downloads `gemma3:4b`:

   ```powershell
   ollama create nahida -f Modelfile
   ```

4. Install the Python package:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

## Start a chat

Make sure Ollama is running, then run this from the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\nahida.ps1
```

Type a message at `Kamu:` and press Enter. Type `/bye` to quit.

The first reply takes longer because the model has to load. Speed depends on your CPU.

## Memory

Nahida remembers earlier chats only when you start her with `nahida.ps1`. `ollama run nahida` does not use this memory.

Chats are saved in `memory.json` as plain text, so anyone with access to your files can read them. When a chat passes 20 exchanges, she shortens the oldest ones into notes, and small details may be lost.

`memory.json` is created on your first chat, and Git ignores it so your chats stay off GitHub.

To tell her about yourself before the first chat, copy the example file:

```powershell
Copy-Item memory.json.example memory.json
```

Then fill in `notes`, using `\n` between lines:

```json
{
  "notes": "- Namaku Budi.\n- Aku suka kopi susu.",
  "history": []
}
```

To make her forget everything, quit the chat and delete the file:

```powershell
Remove-Item memory.json
```

## Architecture

Everything runs on your computer. `chat.py` handles the conversation, and Ollama runs the language model.

```mermaid
flowchart LR
    User([You]) <--> Chat["chat.py"]
    Launcher["nahida.ps1"] -->|starts| Chat
    Modelfile -->|persona| Chat
    Chat <-->|chats and notes| Memory[("memory.json")]
    Chat <-->|prompt and reply| Ollama["Ollama"]
    Ollama --> Model["gemma3:4b"]
```

| File | Purpose |
|---|---|
| `nahida.ps1` | Starts `chat.py` with the project's own Python environment |
| `chat.py` | Shows the chat, builds prompts, and manages memory |
| `Modelfile` | Sets the base model, the temperature, and Nahida's persona |
| `memory.json` | Stores your recent messages and long-term notes |
| `memory.json.example` | Empty memory file to copy from |
| `test_chat.py` | Tests the memory features |

## How it works

### What happens when you send a message

1. `chat.py` loads your notes and recent messages from `memory.json`.
2. It builds a prompt from the parts listed below.
3. It sends the prompt to Ollama, and an animation plays while the model gets ready.
4. The reply appears on screen as the model writes it.
5. Your message and the reply are saved. If the model fails, nothing is saved.

### What the model sees

The model itself remembers nothing between messages, so every prompt carries the full context, in this order:

| Part | Source | Why it is there |
|---|---|---|
| Persona and lore | `Modelfile` | Tells the model who Nahida is |
| Long-term notes | `memory.json` | Reminds her of facts about you |
| Example replies | `EXAMPLES` in `chat.py` | Shows her tone, which small models copy better than rules |
| Recent messages | `memory.json` | Keeps the conversation going |
| Your new message | You | The message she replies to |
| Short reminder | `REMINDER` in `chat.py` | Repeats the key rules at the end, where a small model follows them best |

### How long-term memory works

A long conversation would make the prompt slow and too big for the model. `chat.py` prevents that:

1. Once more than 40 messages are stored, all but the latest 20 are summarized.
2. The model turns the old messages into up to about 10 short notes.
3. Only your messages are summarized. Nahida's replies are left out, so things she made up do not become facts.
4. The summarized messages are removed, and the notes stay.

You can open `memory.json` at any time to correct a note.

### Limits

- The model is small, so Nahida can misunderstand you or invent details.
- She has no internet access, so she knows nothing about current news, weather, or places near you.
- Each `memory.json` holds one person's memory.

## Customize

| To change | Edit | Then |
|---|---|---|
| Personality or lore | The `SYSTEM` text in `Modelfile` | Restart the chat |
| Model or temperature | `FROM` or `PARAMETER` in `Modelfile` | Run `ollama create nahida -f Modelfile` |
| Example replies | `EXAMPLES` in `chat.py` | Restart the chat |

## Troubleshooting

**`ollama` is not recognized**

The terminal still has the old PATH. Sign out of Windows and back in, or fix the current terminal only:

```powershell
$env:Path += ";$env:LOCALAPPDATA\Programs\Ollama"
```

**Nahida cannot connect to Ollama**

Open the Ollama app from the Start menu and try again.

**Nahida gets the lore wrong**

Small models sometimes make things up. Add the correct fact to `SYSTEM` in `Modelfile`.

## Run the tests

```powershell
.\.venv\Scripts\python.exe -m unittest
```

## Credits

This is an unofficial fan project. Nahida and Genshin Impact belong to HoYoverse.
