"""Tests for move_repos.py: the move itself, worktrees inside and outside the repo, and what it refuses.
Usage: python3 scripts/test_move_repos.py"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / "move_repos.py"


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


class Move(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(d.cleanup)
        self.tmp = pathlib.Path(d.name).resolve()
        self.home = self.tmp / "h"
        for name in ("web", "my api"):
            (self.home / name).mkdir(parents=True)
            git(self.home / name, "init", "-q", "-b", "main")
            (self.home / name / "a.txt").write_text("a\n", encoding="utf-8")
            git(self.home / name, "add", "-A")
            git(self.home / name, "commit", "-q", "-m", "init")

    def run_move(self, *args, code=0):
        r = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.home, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return r.stdout

    def test_only_shows_without_go(self):
        self.assertEqual(self.run_move("repos", "web", "my api"), "would move: web -> repos/web\nwould move: my api -> repos/my api\n")
        self.assertTrue((self.home / "web").is_dir() and not (self.home / "repos").exists())

    def test_moves_with_unfinished_work_and_worktrees(self):
        web = self.home / "web"
        (web / "a.txt").write_text("changed\n", encoding="utf-8")
        (web / "new.txt").write_text("new\n", encoding="utf-8")
        git(web, "worktree", "add", "-q", ".worktrees/in", "-b", "in")
        git(web, "worktree", "add", "-q", str(self.tmp / "out"), "-b", "out")
        out = self.run_move("repos", "web", "my api", "--go")
        self.assertEqual(out, "moved: web -> repos/web  (2 worktree(s))\nmoved: my api -> repos/my api\n")
        new = self.home / "repos/web"
        self.assertEqual((new / "new.txt").read_text(encoding="utf-8"), "new\n")
        self.assertIn("M a.txt", git(new, "status", "--porcelain"))
        for tree, branch in ((new / ".worktrees/in", "in"), (self.tmp / "out", "out")):
            self.assertEqual(git(tree, "branch", "--show-current").strip(), branch)
            self.assertIn(tree.as_posix(), git(new, "worktree", "list", "--porcelain").replace("\\", "/"))
        self.assertFalse(web.exists())

    def test_one_refusal_moves_nothing(self):
        (self.home / "repos/web").mkdir(parents=True)
        out = self.run_move("repos", "my api", "web", "--go", code=1)
        self.assertEqual(out, "refused: web: repos/web exists already\nnothing moved\n")
        self.assertTrue((self.home / "my api").is_dir())

    def test_refuses_worktrees_tracked_and_plain_folders(self):
        git(self.home / "web", "worktree", "add", "-q", str(self.home / "wt"), "-b", "w")
        (self.home / "plain").mkdir()
        git(self.home, "init", "-q", "-b", "main")
        git(self.home, "add", "my api")  # an embedded repo, as a submodule is
        out = self.run_move("repos", "wt", "plain", "my api", "--go", code=1)
        self.assertIn("refused: wt: is a worktree or submodule of", out)
        self.assertIn("refused: plain: is no git repo", out)
        self.assertIn("refused: my api: is tracked by the git of this folder", out)
        self.assertIn("refused: web", self.run_move("web", "my api", "--go", code=1))

    def test_usage(self):
        self.run_move("repos", code=2)


if __name__ == "__main__":
    unittest.main()
