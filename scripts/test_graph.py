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
        self.assertEqual(self.log.read_text().splitlines()[1:], [f"{self.tree} extract . --code-only --allow-dedup-shrink --max-workers 4"] * 2)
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

    def test_a_graph_that_gets_smaller_is_still_refreshed(self):
        # like Graphify: after code was removed it refuses to write the smaller graph, unless told that this is fine
        self.bin.write_text(self.bin.read_text().replace('if [ "$1" = extract ]; then', """if [ "$1" = extract ]; then
case "$*" in *--allow-dedup-shrink*) ;; *) if [ -f "$GRAPHIFY_OUT/graph.json" ]; then echo "writing would shrink the graph" >&2; exit 1; fi;; esac;"""))
        self.run_(self.main, "build")
        self.assertEqual(self.run_(self.main, "ready").stdout, "graph: ready (refreshed)\n")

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

    def users_repo(self):
        """Pay.total: called through an edge, by a file that names the class, by a template, and a namesake in another class."""
        g = json.loads(json.dumps(GRAPH))
        g["nodes"] += [node("till", ".close()", 3, "src/till.ts"), node("other", ".total()", 2, "src/other.ts")]
        g["links"].append({"source": "till", "target": "total", "relation": "calls", "source_file": "src/till.ts"})
        pathlib.Path(f"{self.log}.json").write_text(json.dumps(g))
        self.write("src/till.ts", "import { Pay } from './pay';\nclass Till {\n close() { this.x.total(); }\n}\n")
        self.write("src/shop.ts", "constructor(private pay: Pay) {}\nrun() { return this.pay.total(); }\n")
        self.write("src/pay.html", "{{ total() }}\n")
        self.write("src/other.ts", "class Other { x: Pay;\n total() {}\n}\n")
        self.write("src/list.ts", "cart.total();\n")
        self.commit()
        self.run_(self.main, "build")

    def test_users_keeps_every_text_hit_and_sorts_it(self):
        self.users_repo()
        self.write("src/new.ts", "new Pay().total();\n")  # not committed yet
        out = self.run_(self.main, "users", "Pay.total").stdout
        self.assertIn("users of Pay.total (src/pay.ts:3): 6 other files", out)
        groups = {part.split(" ")[0]: part for part in out.split("\n\n")[1:]}
        self.assertIn("- src/till.ts:3  close() { this.x.total(); }", groups["confirmed"])
        for f in ("src/shop.ts:2", "src/pay.html:1", "src/new.ts:1"):
            self.assertIn(f"- {f} ", groups["likely"])
        self.assertIn("- src/list.ts:1 ", groups["check"])
        self.assertIn("- src/other.ts:2 ", groups["check"])  # names Pay, but the hit is its own total()

    def test_users_through_a_base_class_and_overrides(self):
        g = json.loads(json.dumps(GRAPH))
        g["nodes"] += [node("ctotal", ".total()", 2, "src/card.ts")]
        g["links"].append({"source": "card", "target": "ctotal", "relation": "method", "source_file": "src/card.ts"})
        pathlib.Path(f"{self.log}.json").write_text(json.dumps(g))
        self.write("src/card.ts", "class CardPay extends Pay {\n total() {}\n}\n")
        self.write("src/shop.ts", "function f(p: Pay) { p.total(); }\n")
        self.commit()
        self.run_(self.main, "build")
        self.assertIn("likely (the file also names its class or imports its file): 2\n- src/card.ts:2", self.run_(self.main, "users", "Pay.total").stdout)
        self.assertNotIn("check (", self.run_(self.main, "users", "CardPay.total").stdout)  # shop.ts names only the base

    def test_users_of_a_shared_name_lists_the_definitions(self):
        self.users_repo()
        out = self.run_(self.main, "users", "total").stdout
        self.assertIn("2 definitions", out)
        self.assertIn("src/pay.ts:3 Pay.total", out)
        self.assertIn("- src/list.ts:1 ", out)
        self.assertIn("(src/other.ts:2)", self.run_(self.main, "users", "src/other.ts:total").stdout)

    def test_users_of_a_field_and_without_a_graph(self):
        self.write("src/a.ts", "class A { doneAt: Date }\n")
        self.write("src/b.ts", "x.doneAt = 1\n")
        self.commit()
        out = self.run_(self.main, "users", "A.doneAt")
        self.assertEqual(out.returncode, 0)
        self.assertIn("no code graph: text matches only", out.stdout)
        self.assertIn("- src/b.ts:1  x.doneAt = 1", out.stdout)
        self.assertIn("no line", self.run_(self.main, "users", "A.nothingHere").stdout)

    def test_users_never_drops_files_silently(self):
        for i in range(graph.MAX_CHECK + 5):
            self.write(f"src/x{i}.ts", "cart.total();\n")
        self.commit()
        self.assertIn("… 6 more files: git grep -nw total", self.run_(self.main, "users", "total").stdout)

    def test_review_names_the_files_outside_the_diff(self):
        self.users_repo()
        self.git(self.main, "switch", "-qc", "work")
        self.write("src/pay.ts", SERVICE.replace("return 1", "return 10"))
        self.write("src/shop.ts", "constructor(private pay: Pay) {}\nrun() { return this.pay.total() + 1; }\n")
        self.commit()
        out = self.run_(self.main, "review", "--base", "main").stdout
        self.assertIn("- src/pay.ts:3 Pay.total: src/till.ts:3 (confirmed), src/pay.html:1 (likely); 1 more in the diff", out)
        self.assertNotIn("src/list.ts", out)
        self.assertIn(f"{SCRIPT} users <Class.field>", out)

    def test_templates_that_use_a_directive_through_its_selector(self):
        g = json.loads(json.dumps(GRAPH))
        g["nodes"] += [node("limit", "LimitDirective", 4, "src/limit.ts"), node("onin", ".onInput()", 5, "src/limit.ts"), node("money", "MoneyPipe", 2, "src/limit.ts")]
        g["links"].append({"source": "limit", "target": "onin", "relation": "method", "source_file": "src/limit.ts"})
        pathlib.Path(f"{self.log}.json").write_text(json.dumps(g))
        code = "@Pipe({ name: 'money' })\nexport class MoneyPipe {}\n@Directive({ selector: 'input[appLimit], app-limit:not([off])' })\nexport class LimitDirective {\n  onInput() { return 1; }\n}\nclass Plain {}\n"
        self.write("src/limit.ts", code)
        self.write("src/bill.html", "<div>\n<input [appLimit]=\"2\">{{ x | money }}\n")
        self.write("src/card.html", "<app-limit></app-limit>\n")
        self.write("src/no.html", "<app-limit-more appLimitless> money </app-limit-more>\n")
        self.write("src/a.scss", "[appLimit] { x: y }\n")
        self.commit()
        without = self.run_(self.main, "users", "LimitDirective").stdout
        self.run_(self.main, "build")
        for out in (without, self.run_(self.main, "users", "LimitDirective").stdout, self.run_(self.main, "users", "LimitDirective.onInput").stdout):
            self.assertIn("template (uses LimitDirective through appLimit, app-limit): 2\n- src/bill.html:2  <input", out)
            self.assertIn("- src/card.html:1 ", out)
            self.assertNotIn("src/no.html", out)
            self.assertNotIn("a.scss", out)
        self.assertIn("through money): 1\n- src/bill.html:2", self.run_(self.main, "users", "MoneyPipe").stdout)
        self.assertNotIn("template (", self.run_(self.main, "users", "Plain").stdout)
        self.git(self.main, "switch", "-qc", "work")
        self.write("src/limit.ts", code.replace("return 1", "return 2"))
        self.write("src/card.html", "<app-limit>x</app-limit>\n")
        self.commit()
        self.assertIn("- src/limit.ts LimitDirective: src/bill.html:2\n", self.run_(self.main, "review", "--base", "main").stdout)

    def test_a_changed_constructor_lists_only_files_that_create_the_class(self):
        g = json.loads(json.dumps(GRAPH))
        g["nodes"].append(node("ctor", ".constructor()", 3))
        g["links"] += [{"source": "pay", "target": "ctor", "relation": "method", "source_file": "src/pay.ts"},
                       {"source": "x", "target": "pay", "relation": "calls", "source_file": "src/make.ts"}]
        pathlib.Path(f"{self.log}.json").write_text(json.dumps(g))
        self.write("src/make.ts", "\nnew Pay();\n")
        self.write("src/inject.ts", "f(p: Pay)\n")
        self.commit()
        self.run_(self.main, "build")
        self.git(self.main, "switch", "-qc", "work")
        self.write("src/pay.ts", SERVICE.replace("  total() {", "  constructor(a) {"))
        self.commit()
        out = self.run_(self.main, "review", "--base", "main").stdout
        self.assertIn("Pay.constructor: src/make.ts:2 (confirmed)", out)
        self.assertNotIn("src/inject.ts", out)

    def test_map_names_areas_central_parts_and_entry_points(self):
        self.users_repo()
        g = json.loads(pathlib.Path(f"{self.log}.json").read_text())
        g["nodes"] += [{"id": "rx", "label": "rxjs", "source_file": ""}, {"id": "mainf", "label": "main.ts", "source_file": "src/main.ts", "source_location": "L1"}]
        g["links"] += [{"source": "mainf", "target": "pay", "relation": "imports", "source_file": "src/main.ts"},
                       {"source": "mainf", "target": "rx", "relation": "imports", "source_file": "src/main.ts"}]
        pathlib.Path(f"{self.log}.json").write_text(json.dumps(g))
        self.run_(self.main, "build")
        out = self.run_(self.main, "map").stdout
        self.assertIn("Pay (src/pay.ts:2): 3", out)  # card, till, main; the method counts for its class
        self.assertIn("- src/main.ts", out)
        self.assertNotIn("rxjs", out)
        self.assertEqual(self.run_(self.tree, "map").stdout, "no code graph\n")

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
