"""Tests for history_scan.py: a short history says so; a longer one lists pairs, added kinds and quiet folders.
Usage: python3 scripts/test_history_scan.py"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / "history_scan.py"


class HistoryScan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.git("init", "-q")

    def git(self, *args, date="2026-01-01"):
        env = {**os.environ, "GIT_AUTHOR_DATE": f"{date}T12:00:00", "GIT_COMMITTER_DATE": f"{date}T12:00:00"}
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                       cwd=self.tmp.name, env=env, check=True, capture_output=True)

    def commit(self, files, date):
        for rel, text in files.items():
            p = pathlib.Path(self.tmp.name, rel)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "c", date=date)

    def scan(self):
        return subprocess.run([sys.executable, str(SCRIPT)], cwd=self.tmp.name, capture_output=True, text=True, check=True).stdout

    def test_short_history(self):
        self.commit({"a.py": "1"}, "2026-01-01")
        self.assertIn("History too short (1 commits", self.scan())

    def test_pairs_kinds_and_quiet_folders(self):
        self.commit({f"old/m{i}.py": "x" for i in range(3)}, "2024-01-01")
        self.commit({"routes.py": "0", "en.json": "0", "vi.json": "0"}, "2024-01-02")
        for i in range(1, 21):  # each commit adds a handler, registers it and touches both language files
            self.commit({f"handlers/h{i}.py": "x", f"handlers/h{i}.test.py": "x", f"img/logo{i}.png": "x", "routes.py": str(i), "en.json": str(i), "vi.json": str(i)}, f"2026-01-{i:02d}")
        out = self.scan()
        self.assertIn("- en.json and vi.json: together in 21 commits (changed in 21 and 21)", out)
        self.assertNotIn("test_h1.py", out)  # a file with its own test is not a pair, a test is not a kind
        self.assertNotIn("logo", out)
        self.assertNotIn("- vi.json and en.json", out)
        self.assertIn("- files were added under handlers/ in 20 commits; routes.py changed in 20 of them", out)
        self.assertIn("- handlers/*.py: 20 added, 20 recent; newest handlers/h20.py (2026-01-20), oldest handlers/h1.py (2026-01-01)", out)
        self.assertIn("- old/: 3 files, last change 2024-01-01", out)


if __name__ == "__main__":
    unittest.main()
