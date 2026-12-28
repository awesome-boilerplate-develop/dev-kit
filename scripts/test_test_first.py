"""Tests for test_first.py. Run: python3 scripts/test_test_first.py"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / "test_first.py"
REPORT = ".dev-kit/reports/x.md"


class TestFirst(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = pathlib.Path(self.tmp.name)
        self.git("init", "-q")
        self.commit("a")

    def git(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, name):
        (self.repo / f"{name}.txt").write_text(name)
        self.git("add", f"{name}.txt")
        self.git("commit", "-q", "-m", name)
        return self.git("rev-parse", "--short=7", "HEAD")

    def record(self, *a, code=0):
        r = subprocess.run([sys.executable, str(SCRIPT), REPORT, *a], cwd=self.repo, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout

    def table(self):
        text = (self.repo / REPORT).read_text(encoding="utf-8")
        return [ln for ln in text.split("### Test first")[1].split("\n## ")[0].splitlines() if ln.startswith("|")][2:]

    def test_creates_the_report_and_adds_a_row_per_commit(self):
        a = self.git("rev-parse", "--short=7", "HEAD")
        self.record("huỷ lịch", "a.spec › one", "expected 1, received 0")
        b = self.commit("b")
        self.record("two", "b.spec › two", "expected x | y\nreceived z")
        self.assertEqual(self.table(), [f"| huỷ lịch | a.spec › one | expected 1, received 0 | {a} |",
                                        f"| two | b.spec › two | expected x / y received z | {b} |"])
        text = (self.repo / REPORT).read_text(encoding="utf-8")
        self.assertIn("## Commands run", text)
        self.assertNotIn("Reproduction", text)  # the bug-fixer section of the template

    def test_fills_the_planned_row_in_place(self):
        self.record("first", "t", "expected 1, received 0")
        p = self.repo / REPORT
        p.write_text(p.read_text(encoding="utf-8").replace("- Without a test first", "| Planned | | | |\n| Later | | | |\n- Without a test first"),
                     encoding="utf-8")
        b = self.commit("b")
        self.record("planned", "t2", "expected 2, received 0")
        self.assertEqual(self.table()[1:], [f"| planned | t2 | expected 2, received 0 | {b} |", "| Later | | | |"])

    def test_one_row_per_commit(self):
        self.record("one", "t", "expected 1, received 0")
        before = self.table()
        self.assertIn("already has a row", self.record("two", "t", "expected 1, received 0", code=1))
        self.assertEqual(self.table(), before)

    def test_late_tests_may_share_a_commit(self):
        self.record("one", "t", "after: expected 1, received 0")
        self.record("two", "t", "after: expected 2, received 0")
        self.assertEqual(len(self.table()), 2)

    def test_refuses_a_recorded_behaviour(self):
        self.record("one", "t", "expected 1, received 0")
        self.commit("b")
        self.assertIn("already recorded", self.record("one", "t", "expected 1, received 0", code=1))

    def test_refuses_uncommitted_code(self):
        (self.repo / "a.txt").write_text("changed")
        self.assertIn("HEAD must be the commit with this behaviour", self.record("one", "t", "expected 1, received 0", code=1))
        self.assertFalse((self.repo / REPORT).exists())

    def test_refuses_empty_red(self):
        self.record("one", "t", " ", code=1)

    def test_refuses_a_report_without_the_table(self):
        p = self.repo / REPORT
        p.parent.mkdir(parents=True)
        p.write_text("# Report\n")
        self.assertIn("no 'Test first' section", self.record("one", "t", "expected 1, received 0", code=1))


if __name__ == "__main__":
    unittest.main()
