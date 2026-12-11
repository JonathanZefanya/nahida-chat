import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import chat


class MemoryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patcher = patch.object(chat, "MEMORY_FILE", Path(folder.name) / "memory.json")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_history_and_notes_reach_the_next_prompt(self):
        chat.save_memory({"notes": "- Suka kopi", "history": []})
        with patch.object(chat, "ask", return_value="Halo") as ask:
            chat.chat("Namaku Budi")
            chat.chat("Siapa namaku?")
        contents = [m["content"] for m in ask.call_args.args[1]]
        self.assertEqual(contents[-3:-1], ["Namaku Budi", "Halo"])
        self.assertTrue(contents[-1].startswith("Siapa namaku?"))
        self.assertIn("Suka kopi", ask.call_args.args[0])
        saved = [m["content"] for m in chat.load_memory()["history"]]
        self.assertEqual(saved, ["Namaku Budi", "Halo", "Siapa namaku?", "Halo"])

    def test_failed_answer_is_not_remembered(self):
        with patch.object(chat, "ask", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                chat.chat("Halo")
        self.assertEqual(chat.load_memory()["history"], [])

    def test_compact_keeps_recent_messages_and_survives_failure(self):
        history = [{"role": "user", "content": str(i)} for i in range(chat.MAX_HISTORY + 2)]
        chat.save_memory({"notes": "", "history": history})
        with patch.object(chat, "ask", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                chat.compact()
        self.assertEqual(chat.load_memory()["history"], history)
        history[1] = {"role": "assistant", "content": "karangan Nahida"}
        chat.save_memory({"notes": "", "history": history})
        with patch.object(chat, "ask", return_value="- Catatan") as ask:
            chat.compact()
        self.assertNotIn("karangan Nahida", ask.call_args.args[1][0]["content"])
        memory = chat.load_memory()
        self.assertEqual(memory["notes"], "- Catatan")
        self.assertEqual(memory["history"], history[-chat.KEEP_HISTORY:])


if __name__ == "__main__":
    unittest.main()
