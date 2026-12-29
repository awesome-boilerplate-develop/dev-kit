"""Tests for pr_findings.py. Usage: python3 scripts/test_pr_findings.py"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / "pr_findings.py"


class PrFindings(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = pathlib.Path(self.tmp.name).resolve() / "main"
        self.git("init", "-q", "-b", "main", str(self.dir), cwd=self.tmp.name)
        self.file = self.dir / ".dev-kit" / "pr-findings.md"

    def git(self, *args, cwd=None):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd or self.dir, check=True, capture_output=True)

    def run_it(self, *args, cwd=None, code=0):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.dir, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout

    def test_suggested_on_the_second_pull_request(self):
        self.assertEqual(self.run_it("add", "12", "scanner", "ts:S1", "no nested ternary"), "noted\n")
        self.assertEqual(self.run_it("add", "#12", "Scanner", "ts:S1", "no nested ternary"), "already noted\n")
        self.assertEqual(self.run_it("repeated"), "nothing repeated\n")
        self.assertIn("repeated: scanner ts:S1 on 2 pull requests (#12, #15): no nested ternary", self.run_it("add", "15", "scanner[bot]", "S1", "x"))
        self.assertIn("ts:S1 on 2", self.run_it("repeated"))

    def test_only_the_rule_just_added_is_named(self):
        for pr in ("1", "2"):
            self.run_it("add", pr, "scanner", "A1", "a")
        self.assertEqual(self.run_it("add", "2", "scanner", "B1", "b"), "noted\n")

    def test_not_suggested_when_declined_or_already_a_rule(self):
        for rule in ("S12", "S34"):
            for pr in ("1", "2"):
                self.run_it("add", pr, "scanner", rule, "a")
        self.run_it("decline", "typescript:S12")
        std = self.dir / ".dev-kit" / "standards" / "coding"
        std.mkdir(parents=True)
        (std / "x.md").write_text("- C1 When … (S345)")
        self.assertIn("S34 on 2", self.run_it("repeated"))
        (std / "x.md").write_text("- C1 When … (typescript:S34)")
        self.assertEqual(self.run_it("repeated"), "nothing repeated\n")
        self.assertEqual(self.run_it("add", "3", "scanner", "S12", "a"), "noted\n")

    def test_a_worktree_writes_to_the_main_checkout(self):
        self.git("commit", "-q", "--allow-empty", "-m", "x")
        tree = self.dir.parent / "tree"
        self.git("worktree", "add", "-q", str(tree))
        self.run_it("add", "1", "scanner", "A1", "a", cwd=tree)
        self.assertIn("| 1 | scanner | A1 | a |", self.file.read_text(encoding="utf-8"))
        self.assertFalse((tree / ".dev-kit").exists())

    def test_cells_stay_in_one_row(self):
        self.run_it("add", "1", "scanner", "A1", "use a | b\nnot c — ổn")
        self.assertIn("| use a / b not c — ổn |", self.file.read_text(encoding="utf-8"))
        self.assertEqual(self.run_it("add", "1", "scanner", "A1", "again"), "already noted\n")

    def test_usage_errors_write_nothing(self):
        for args in ((), ("add", "1", "scanner"), ("add", "abc", "scanner", "A1", "a"), ("add", "1", "scanner", " ", "a"), ("drop",)):
            self.run_it(*args, code=2)
        self.assertFalse(self.file.exists())
        self.run_it("repeated", cwd=self.dir.parent, code=2)  # not a repo

    def test_git_does_not_see_the_file(self):
        self.run_it("add", "1", "scanner", "A1", "a")
        out = subprocess.run(["git", "status", "--porcelain"], cwd=self.dir, capture_output=True, text=True).stdout
        self.assertEqual(out, "")


if __name__ == "__main__":
    unittest.main()
