"""Tests for graph-ready.sh with stand-in tools that only write their index file.
Usage: python3 scripts/test_graph_ready.py"""
import os
import pathlib
import subprocess
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / "graph-ready.sh"
FAKE = """#!/bin/sh
echo "$PWD $*" >> "$LOG"
[ -z "$BREAK" ] || { echo "cannot parse"; exit 3; }
mkdir -p %s && touch %s
"""


@unittest.skipIf(os.name == "nt", "the stand-in tools are shell scripts")
class GraphReady(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(self.tmp.name).resolve()
        self.main, self.tree, self.log, bin_ = d / "main", d / "tree", d / "log", d / "bin"
        bin_.mkdir()
        for tool, index in (("codegraph", ".codegraph/codegraph.db"), ("code-review-graph", ".code-review-graph/graph.db")):
            (bin_ / tool).write_text(FAKE % (index.split("/")[0], index))
            (bin_ / tool).chmod(0o755)
        self.env = {**os.environ, "PATH": f"{bin_}{os.pathsep}{os.environ['PATH']}", "LOG": str(self.log)}
        self.git(d, "init", "-q", str(self.main))
        self.git(self.main, "commit", "-q", "--allow-empty", "-m", "x")
        self.git(self.main, "worktree", "add", "-q", str(self.tree))

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, cwd, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True,
                              capture_output=True, text=True).stdout

    def ready(self, cwd, **env):
        r = subprocess.run(["bash", str(SCRIPT)], cwd=cwd, env={**self.env, **env}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.splitlines()

    def index_main(self):
        for f in (".codegraph/codegraph.db", ".code-review-graph/graph.db"):
            (self.main / f).parent.mkdir()
            (self.main / f).touch()

    def test_no_index_anywhere_builds_nothing(self):
        self.assertEqual(self.ready(self.tree), ["codegraph: no index", "code-review-graph: no index"])
        self.assertFalse(self.log.exists())

    def test_main_checkout_is_refreshed(self):
        self.index_main()
        self.assertEqual(self.ready(self.main), ["codegraph: ready (refreshed)", "code-review-graph: ready (refreshed)"])
        self.assertEqual(self.log.read_text().splitlines(), [f"{self.main} sync", f"{self.main} update -q"])

    def test_worktree_builds_its_own_then_refreshes_and_stays_clean(self):
        self.index_main()
        (self.tree / "sub").mkdir()
        self.assertEqual(self.ready(self.tree / "sub"), ["codegraph: ready (built)", "code-review-graph: ready (built)"])
        self.assertEqual(self.log.read_text().splitlines(), [f"{self.tree} init", f"{self.tree} build -q"])
        self.assertEqual(self.ready(self.tree), ["codegraph: ready (refreshed)", "code-review-graph: ready (refreshed)"])
        self.assertEqual(self.git(self.tree, "status", "--porcelain"), "")

    def test_a_failing_tool_is_named_and_does_not_stop_the_work(self):
        self.index_main()
        self.assertEqual(self.ready(self.tree, BREAK="1")[0], "codegraph: failed: cannot parse")


if __name__ == "__main__":
    unittest.main()
