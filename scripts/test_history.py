"""Tests for history.py. Usage: python3 scripts/test_history.py"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

import history

SCRIPT = pathlib.Path(__file__).resolve().parent / "history.py"


class Numbers(unittest.TestCase):
    def test_what_is_a_ticket(self):
        for message, want in {
            "Fix: Bug 300213": ["300213"], "30965 login page": ["30965"], "fix(300213): keep the point": ["300213"],
            "300335 300356": ["300335", "300356"], "feat: export page (WI 300507)": ["300507"], "PROJ-12: login": ["PROJ-12"],
            "Merged PR 41234: Reports\n\nRelated work items: #300958": ["300958"], "fix login, closes #42": ["42"],
            "Merged PR 1: x\n\n- 30142 price list": ["30142"],
        }.items():
            self.assertEqual(history.tickets_in(message), want, message)

    def test_what_is_not(self):
        for message in ("add login (#12)", "Merge pull request #12 from a/b", "Merged PR 41234: Reports", "release 1.20.2", "copyright 2026",
                        "read UTF-8 and SHA-256", "fix 500 error", "deploy 20261227", "limit 23.34567", "port 127.0.0.1:18080",
                        "fix typing\n\n123.456 then 7 gave 1234567, now 123456 stays", "x\n\nCo-authored-by: Bot 123456 <a@b>"):
            self.assertEqual(history.tickets_in(message), [], message)


class Script(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name).resolve()
        self.main, self.tree = self.dir / "main", self.dir / "tree"
        self.git(self.dir, "init", "-q", "-b", "main", str(self.main))
        self.change("src/old.ts", "a\nb\nc\nd\n", "Bug 300101: first")
        self.git(self.main, "mv", "src/old.ts", "src/pay.ts")
        self.change("src/pay.ts", "a\nb\nc\nd\ne\n", "tidy up")
        self.change("src/pay.ts", "a\nb\nc\nd\ne\nf\n", "Bug 300213: rounding")
        self.change("src/other.ts", "x\n", "Bug 300999: elsewhere")
        self.write(".dev-kit/.gitignore", "*\n")
        self.write(".dev-kit/tickets/17-pay/300213/ticket.md", "# Rounding\n")
        self.write(".dev-kit/reports/bug-300213.md", "# Report\n")
        self.write(".dev-kit/reports/bug-300213.pr-body.md", "300213\n")
        self.write(".dev-kit/specs/pay.md", "Touches src/pay.ts\n")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, cwd, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True, capture_output=True)

    def write(self, file, text):
        f = self.main / file
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def change(self, file, text, message):
        self.write(file, text)
        self.git(self.main, "add", "-A")
        self.git(self.main, "commit", "-q", "-m", message)

    def run_(self, cwd, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")

    def test_tickets_with_their_documents_newest_first(self):
        out = self.run_(self.main / "src", "pay.ts").stdout
        self.assertIn("history of src/pay.ts: 2 tickets in 2 commits; 1 commits name none", out)
        self.assertLess(out.index("- 300213"), out.index("- 300101"))  # the older one through the rename
        self.assertIn("    .dev-kit/tickets/17-pay/300213/ticket.md, .dev-kit/reports/bug-300213.md\n", out)
        self.assertNotIn("pr-body", out)
        self.assertNotIn("300999", out)
        self.assertIn("not in .dev-kit/tickets", out)
        self.assertIn("Documents that name it: .dev-kit/specs/pay.md", out)
        self.assertIn("tidy up", out)

    def test_a_folder_and_a_worktree(self):
        self.assertIn("300999", self.run_(self.main, "src").stdout)
        self.git(self.main, "worktree", "add", "-q", str(self.tree))
        self.assertIn(str(self.main / ".dev-kit/tickets/17-pay/300213/ticket.md"), self.run_(self.tree, "src/pay.ts").stdout)

    def test_a_short_number_needs_its_sign_in_a_document(self):
        self.change("src/a.ts", "x\n", "closes #42")
        self.write(".dev-kit/reports/one.md", "42 tests pass\n")
        self.write(".dev-kit/reports/two.md", "for #42\n")
        out = self.run_(self.main, "src/a.ts").stdout
        self.assertIn("two.md", out)
        self.assertNotIn("one.md", out)

    def test_nothing_to_say_is_no_error(self):
        self.write("src/new.ts", "x")
        r = self.run_(self.main, "src/new.ts", "../elsewhere.ts")
        self.assertEqual(r.returncode, 0)
        self.assertIn("history of src/new.ts: no commit changed it", r.stdout)
        self.assertIn("../elsewhere.ts: not in this repo", r.stdout)
        self.assertEqual(self.run_(self.dir, "x").stdout, "not in a git repo\n")
        self.assertEqual(self.run_(self.main).returncode, 2)

    def test_long_histories_are_cut_and_say_so(self):
        for i in range(history.MAX_TICKETS + 2):
            self.change("src/hub.ts", f"{i}\n", f"Bug {200000 + i}: x")
        self.assertIn("- older: 200001, 200000", self.run_(self.main, "src/hub.ts").stdout)


if __name__ == "__main__":
    unittest.main()
