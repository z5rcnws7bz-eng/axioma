import sqlite3
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from agents.protocol import normalize
from orchestrator import memory


class EventTests(unittest.TestCase):
    def test_integrity_and_writer_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with patch.object(memory, "DATABASE", root / "test.db"), patch.object(memory, "RUNTIME", root):
                with memory.writer() as db:
                    receipt = memory.emit(db, "test", "evidence", {"a": 1})
                    with self.assertRaises(RuntimeError):
                        with memory.writer():
                            self.fail("concurrent writer")
                    with self.assertRaises(sqlite3.IntegrityError):
                        db.execute("UPDATE events SET payload='corrupt'")
                    with memory.reader() as reader:
                        self.assertEqual(memory.events(reader)[0][3], receipt)
                    self.assertNotEqual(memory.verify_chain(db), memory.ZERO)

    def test_worker_cannot_set_verification_status(self):
        message = normalize('{"hypothesis":"test","verification_status":"Formally verified"}',
                            "reviewer", "allowed", "generate", "run")
        self.assertEqual(message["verification_status"], "Proposed conjecture")
        with self.assertRaises(ValueError):
            normalize('{"assumptions":"not a list"}', "reviewer", "allowed", "generate", "run")
