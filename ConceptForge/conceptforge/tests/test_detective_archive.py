import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.detective_archive import save_attempt
from core.mistake_detective import CASES, check


class TestArchive(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "attempts"
        mock = patch("core.detective_archive.directory", return_value=self.root)
        mock.start()
        self.addCleanup(mock.stop)
        self.one = check(CASES[0], 3, "16")

    def test_one_file_per_check(self):
        p = save_attempt(self.one, "Beginner")
        q = save_attempt(check(CASES[0], 3, "16"), "Beginner")
        self.assertNotEqual(p, q)
        self.assertEqual(len(list(self.root.glob("*.json"))), 2)

    def test_history_retained(self):
        p = save_attempt(self.one, "Beginner")
        for reply in ("first", "second"):
            save_attempt(self.one, "Beginner", coaching={"prompt": "α", "reply": reply}, reasoning="test")
        save_attempt(self.one, "Beginner", failure="CF-503", reasoning="sample")
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(len(data["events"]), 4)
        self.assertEqual(data["coaching"]["reply"], "second")
        self.assertEqual(data["events"][1]["coaching"]["reply"], "first")
        self.assertEqual(data["events"][-1]["code"], "CF-503")
        self.assertNotIn("profile", data)

    def test_corrupt_file_preserved(self):
        p = save_attempt(self.one, "Beginner")
        p.write_text("invalid")
        with self.assertRaises(ValueError):
            save_attempt(self.one, "Beginner")
        self.assertEqual(p.read_text(), "invalid")

    def test_failed_replace_preserves_previous(self):
        p = save_attempt(self.one, "Beginner")
        before = p.read_bytes()
        with patch("core.detective_archive.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                save_attempt(self.one, "Beginner", failure="CF-503")
        self.assertEqual(before, p.read_bytes())
        self.assertEqual(list(self.root.iterdir()), [p])

    def test_reject_bad_id(self):
        with self.assertRaises(ValueError):
            save_attempt({**self.one, "id": "../escape"}, "Beginner")
