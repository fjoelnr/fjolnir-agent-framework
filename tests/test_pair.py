import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import check_pair


class PairTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.head = "b" * 40
        self.data = dict(base="a" * 40, head=self.head, files=["code"],
                         author="Claude Code", reviewer="Codex",
                         test_log="tests", review_log="review")
        (self.root / "tests").write_text(self.head + "\ncommand\nEXIT 0")
        (self.root / "review").write_text(self.head + "\nPASS\nreason " + self.head)

    def verify(self, dirty=""):
        path = self.root / "receipt.json"
        path.write_text(json.dumps(self.data))
        with patch.object(check_pair, "git", side_effect=[self.head, dirty, "", "code"]):
            check_pair.check(path)

    def test_ready(self):
        self.verify()

    def test_dirty(self):
        with self.assertRaises(ValueError):
            self.verify("M code")

    def test_invalid(self):
        for key, value in (("reviewer", "Claude Code"), ("head", "c" * 40),
                           ("files", ["other"]), ("test_log", "review")):
            with self.subTest(key=key), patch.dict(self.data, {key: value}):
                with self.assertRaises(ValueError):
                    self.verify()

    def test_failed_command(self):
        (self.root / "tests").write_text(self.head + "\ncommand\nEXIT 1")
        with self.assertRaisesRegex(ValueError, "test failed"):
            self.verify()

    def test_evidence(self):
        for body in ("old\nPASS\nreason", self.head + "\nBLOCKED\nreason", ""):
            (self.root / "review").write_text(body)
            with self.assertRaises(ValueError):
                self.verify()
        (self.root / "review").unlink()
        with self.assertRaises(FileNotFoundError):
            self.verify()
