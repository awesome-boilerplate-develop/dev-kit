"""Tests for graph.py. A stand-in Graphify writes a prepared graph and records how it was called.
Usage: python3 scripts/test_graph.py"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import graph

SCRIPT = pathlib.Path(__file__).resolve().parent / "graph.py"
FAKE = """#!/bin/sh
env > "%(log)s.env"; echo "$PWD $*" >> "%(log)s"
if [ -f "%(log)s.break" ]; then echo "  warning: skill at x is old. Run 'graphify install'" >&2; echo "cannot parse" >&2; exit 3; fi
if [ "$1" = extract ]; then mkdir -p "$GRAPHIFY_OUT" && cp "%(log)s.json" "$GRAPHIFY_OUT/graph.json"
else echo "  warning: skill at x is old. Run 'graphify install'" >&2; i=0; while [ $i -lt 100 ]; do echo "line $i"; i=$((i+1)); done; exit 3; fi
"""
SERVICE = """import { x } from 'y';
export class Pay {
  total() {
    return 1;
  }

  /** gives money back */
  refund() {
    return 2;
  }
}
export function round() { return 3; }
"""


def node(id_, label, line, file="src/pay.ts"):
    return {"id": id_, "label": label, "_callable": True, "source_file": file, "source_location": f"L{line}"}


GRAPH = {"nodes": [node("pay", "Pay", 2), node("total", ".total()", 3), node("refund", ".refund()", 8), node("round", "round()", 12),
                   node("card", "CardPay", 1, "src/card.ts")],
         "links": [{"source": "pay", "target": t, "relation": "method", "source_file": "src/pay.ts"} for t in ("total", "refund")]
         + [{"source": "card", "target": "pay", "relation": "inherits", "source_file": "src/card.ts"}]}


class Pure(unittest.TestCase):
    def test_a_changed_line_belongs_to_the_function_above_it(self):
        found = graph.changed_functions(GRAPH, {"src/pay.ts": {2, 4, 9}, "a.css": {1}})
        self.assertEqual([(f[1], f[2], f[3]) for f in found], [(3, "Pay", "total"), (8, "Pay", "refund")])

    def test_what_counts_as_a_test_file(self):
        for f in ("src/a.spec.ts", "tests/a.py", "pkg/test_a.py", "a_test.go", "src/FooTests.cs", "e2e/login.ts"):
            self.assertTrue(graph.TEST_FILE.search(f), f)
        for f in ("src/latest.ts", "src/contest/a.ts", "src/inspect.ts", "src/testimonial.ts"):
            self.assertFalse(graph.TEST_FILE.search(f), f)


@unittest.skipIf(os.name == "nt", "the stand-in Graphify is a shell script")
class Script(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(self.tmp.name).resolve()
        self.main, self.tree, self.log = d / "main", d / "tree", d / "log"
        self.bin = d / "tools" / f"graphify-{graph.VERSION}" / "bin" / "graphify"
        self.bin.parent.mkdir(parents=True)
        self.bin.write_text(FAKE % {"log": self.log})
        self.bin.chmod(0o755)
        pathlib.Path(f"{self.log}.json").write_text(json.dumps(GRAPH))
        self.env = {**os.environ, "DK_TOOLS_DIR": str(d / "tools"), "OPENAI_API_KEY": "secret"}
        self.git(d, "init", "-q", "-b", "main", str(self.main))
        self.write("src/pay.ts", SERVICE)
        self.write("src/card.ts", "class CardPay extends Pay {}\n")
        self.commit()
        self.git(self.main, "worktree", "add", "-q", str(self.tree))

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, cwd, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True,
                              capture_output=True, text=True).stdout

    def write(self, file, text, root=None):
        f = (root or self.main) / file
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)

    def commit(self, root=None):
        self.git(root or self.main, "add", "-A")
        self.git(root or self.main, "commit", "-q", "-m", "x")

    def run_(self, cwd, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd, env=self.env, capture_output=True, text=True)

    def test_no_graph_anywhere_builds_nothing(self):
        self.assertEqual(self.run_(self.tree, "ready").stdout, "graph: no code graph\n")
        self.assertEqual(self.run_(self.tree, "review", "--base", "main").stdout, "no code graph\n")
        self.assertFalse(self.log.exists())

    def test_worktree_builds_its_own_then_refreshes_and_stays_clean(self):
        self.assertEqual(self.run_(self.main, "build").stdout, "graph: ready (built)\n")
        self.assertEqual(self.run_(self.tree / "src", "ready").stdout, "graph: ready (built)\n")
        self.assertEqual(self.run_(self.tree, "ready").stdout, "graph: ready (refreshed)\n")
        self.assertEqual(self.log.read_text().splitlines()[1:], [f"{self.tree} extract . --code-only --max-workers 4"] * 2)
        self.assertEqual(self.git(self.tree, "status", "--porcelain"), "")

    def test_an_index_of_the_earlier_tools_means_yes(self):
        (self.main / ".codegraph").mkdir()
        self.assertEqual(self.run_(self.tree, "ready").stdout, "graph: ready (built)\n")

    def test_no_api_key_and_no_self_update(self):
        self.run_(self.main, "build")
        env = pathlib.Path(f"{self.log}.env").read_text()
        self.assertNotIn("secret", env)
        self.assertIn("GRAPHIFY_NO_AUTO_REFRESH=1", env)

    def test_failures_are_named_and_do_not_stop_the_work(self):
        self.run_(self.main, "build")
        pathlib.Path(f"{self.log}.break").touch()
        r = self.run_(self.main, "ready")
        self.assertEqual((r.returncode, r.stdout), (0, "graph: failed: cannot parse\n"))
        self.assertEqual(self.run_(self.main, "review", "--base", "main").stdout, "graph review failed: cannot parse\n")
        self.assertEqual(self.run_(self.main, "review", "--base", "nope").stdout, "graph review failed: unknown base 'nope'\n")
        self.bin.unlink()
        self.assertIn("not installed", self.run_(self.main, "ready").stdout)

    def test_review(self):
        self.run_(self.main, "build")
        self.write("src/pay.ts", SERVICE.replace("return 1", "return 10").replace("return 2", "return 20").replace("return 3", "return 30"), self.tree)
        self.write("src/card.spec.ts", "new CardPay().total()\n", self.tree)  # names a subclass, not Pay
        self.write("src/list.spec.ts", "other.refund()\n", self.tree)         # the same method name, another class
        self.write("src/pay.html", "x\n", self.tree)
        self.commit(self.tree)
        out = self.run_(self.tree, "review", "--base", "main").stdout.splitlines()
        self.assertEqual(out[0], "graph review: 3 changed functions in 1 files, 2 not named by any test")
        self.assertIn("- src/pay.ts (2 of 3): refund:8 round:12", out)
        self.assertTrue(out[-1].startswith("1 more changed files"), out)

    def test_query_is_cut_and_keeps_the_exit_code(self):
        self.assertEqual(self.run_(self.main, "def", "x").returncode, 4)
        self.run_(self.main, "build")
        r = self.run_(self.main, "def", "x")
        self.assertEqual(r.returncode, 3)
        self.assertIn("20 more lines", r.stdout)
        self.assertNotIn("graphify install", r.stderr)

    def test_other_graphify_commands_are_refused(self):
        for cmd in ("hook", "extract", "claude", ""):
            self.assertNotEqual(self.run_(self.main, cmd, "install").returncode, 0, cmd)
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
