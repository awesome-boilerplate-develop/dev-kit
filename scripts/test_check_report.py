"""Tests for check_report.py: reports that must pass and ways a report could slip through.
Usage: python3 scripts/test_check_report.py"""
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / "check_report.py"


def report(certain="", suspect="", verdict="GO", diff="", result="PASS: 12 tests", criteria="- Criteria: all met, 3 of 3"):
    if diff and "Last review" not in diff:
        diff += f"\n- Last review: {diff.split('...')[1]} — fixes after it: none"
    return f"""## Commands run
| Command | Result |
|---|---|
| make check | {result} |

## Review setup (required)
{diff}
- Depth: one — reason: small diff: 1 file, 3 lines
- Graph: no code graph
- Standards applied: none

## Review
Verdict: {verdict}
{criteria}

### Certain findings
| Severity | Conf. | file:line | Finding (what, when it happens, impact, fix) | Rule | Status |
|---|---|---|---|---|---|
{certain}

### Suspect findings (do not block)
| Severity | Conf. | file:line | Finding | Rule |
|---|---|---|---|---|
{suspect}
"""


def story(*rows, without="none", controller="dk:story-runner", ui="- UI check: no screen changed", shared="- Shared code: nothing of that kind was needed"):
    """A story-runner report with these rows in its Test first table."""
    table = "\n".join(rows)
    return f"""# Report: card

> Controller: {controller} · Date: 2026-12-25

## Tests
{ui}
{shared}

### Test first (dk:story-runner)
| Behaviour | Test | Red: what failed before the code | Commit |
|---|---|---|---|
{table}
- Without a test first: {without}

""" + report()


ROW = "| staff cancel records staff | cancel.spec.ts › records staff | Expected \"staff\", received undefined | a1b2c3d |"



def bug(how, *ways, only="no"):
    """The Reproduction section of a bug-fixer report."""
    table = "\n".join(ways)
    return f"""### Reproduction (dk:bug-fixer)
- Reproduced: {how}
| How it may behave | Source | Test | Before the fix | After the fix |
|---|---|---|---|---|
{table}
- Only one way: {only}

"""


WAY = "| sends the message again after it was handled | broker docs | a.test.js › resend | fails: 4 left, expected 7 | works |"


class CheckReport(unittest.TestCase):
    def run_check(self, text, cwd, *args):
        path = pathlib.Path(cwd) / "report.md"
        path.write_text(text, encoding="utf-8")
        return subprocess.run([sys.executable, str(SCRIPT), str(path), *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")

    def check(self, text, *args):
        with tempfile.TemporaryDirectory() as d:
            return self.run_check(text, d, *args)

    def test_located_fixed_blocker_with_go_passes(self):
        r = self.check(report("| blocker | 90 | src/pay.ts:12 | total is negative when qty is 0 | — | fixed |"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_criteria_not_met_is_a_blocker(self):
        def row(severity, status="open"):
            return f"| {severity} | 95 | src/a.py:3 | After No the popup closes, criterion 2 says it stays | — | {status} |"
        unmet = "- Criteria: not met: 2 \"the popup stays after No\", see src/a.py:3"
        self.assertIn("no certain blocker is open", self.check(report(row("major"), criteria=unmet)).stdout)
        self.assertIn("verdict is GO", self.check(report(row("blocker"), criteria=unmet)).stdout)
        self.assertNotIn("FAIL", self.check(report(row("blocker"), verdict="NO-GO", criteria=unmet)).stdout)
        self.assertIn("no certain blocker is open", self.check(report(row("blocker", "fixed a1b2c3d"), criteria=unmet)).stdout)
        for ok in ("all met, 2 of 2", "**all met**", "none: a refactoring", "not checked: 3, needs the real API", "all met, not met: none"):
            self.assertNotIn("FAIL", self.check(report(criteria=f"- Criteria: {ok}")).stdout)
        self.assertIn("missing 'Criteria:'", self.check(report(criteria="")).stdout)
        self.assertIn("still the template's", self.check(report(criteria="- Criteria: <all met, N of N | not met: x>")).stdout)

    def test_story_with_red_evidence_passes(self):
        r = self.check(story(ROW))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_story_without_the_table_fails(self):
        r = self.check("> Controller: dk:story-runner\n\n" + report())
        self.assertIn("no 'Test first' table", r.stdout)

    def test_story_table_without_rows_needs_a_reason(self):
        for without in ("none", "", "<files> — <reason>", "none (all covered)"):
            self.assertIn("Test first table has no row", self.check(story(without=without)).stdout, without)
        r = self.check(story(without="src/app/card.scss — layout only"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_story_row_without_red_evidence_fails(self):
        for red in ("", "-", "yes", "red", "failed", "FAIL", "n/a", "có", "đỏ", "not run", "không chạy", "1 failed", "<message>"):
            r = self.check(story(f"| staff | cancel.spec.ts | {red} | a1b2c3d |"))
            self.assertIn("says nothing about how the test failed", r.stdout, red)
        for red in ("Cannot find module './cancel'", "TS2339: Property 'cancelledBy' does not exist", "error TS2554: Expected 1 arguments",
                    "Test suite failed to run"):
            r = self.check(story(f"| staff | cancel.spec.ts | {red} | a1b2c3d |"))
            self.assertIn("only shows that the code did not compile", r.stdout, red)
        for red in ("TS2339 first, then with the field added: expected 'staff', received undefined", "after: broke the filter, got 3 rows, expected 1",
                    "TypeError: service.cancel is not a function"):
            r = self.check(story(f"| staff | cancel.spec.ts | {red} | a1b2c3d |"))
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_test_green_at_once_must_be_seen_failing(self):
        for red in ("green at once: the window rule already covers it", "Passed on first run, kept as a guard"):
            r = self.check(story(f"| past window | a.spec.ts | {red} | a1b2c3d |"))
            self.assertIn("was green at once", r.stdout, red)
        for red in ("after: green at once; broke the window check: expected false, received true",
                    "Passed on first run. Removed the validator: expected ['x'], received []"):
            r = self.check(story(f"| past window | a.spec.ts | {red} | a1b2c3d |"))
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_story_row_without_test_or_commit_fails(self):
        self.assertIn("names no test", self.check(story("| staff | - | expected staff, got undefined | a1b2c3d |")).stdout)
        self.assertIn("names no commit", self.check(story("| staff | a.spec.ts | expected staff, got undefined | pending |")).stdout)
        self.assertIn("the template has 4", self.check(story("| staff | a.spec.ts | expected staff, got undefined |")).stdout)

    def test_story_table_is_checked_whatever_the_controller_line_says(self):
        r = self.check(story("| staff | a.spec.ts | yes | a1b2c3d |", controller="dk:pre-pr-check"))
        self.assertIn("says nothing about how the test failed", r.stdout)

    def test_other_controllers_need_no_test_first_table(self):
        for c, extra in (("dk:bug-fixer", bug("in the real thing")), ("dk:pre-pr-check", "")):
            r = self.check(f"> Controller: {c}\n\n{extra}" + report())
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_bug_report_says_how_it_was_reproduced(self):
        self.assertIn("no 'Reproduction' section", self.check("> Controller: dk:bug-fixer\n\n" + report()).stdout)
        for how in ("", "in the real thing | with a model of <what cannot run here>", "with a model of <what cannot run here>", "yes"):
            self.assertIn("Reproduction:", self.check(bug(how) + report()).stdout, how)

    def test_a_model_needs_every_way_tested(self):
        two = (WAY, "| sends the message again while the first is handled | broker docs | a.test.js › overlap | works | works |")
        self.assertEqual(self.check(bug("with a model of the broker", *two) + report()).returncode, 0)
        r = self.check(bug("with a model of the broker", WAY) + report())
        self.assertIn("fewer than 2 ways", r.stdout)
        r = self.check(bug("with a model of the broker", WAY, only="the protocol allows one resend after the acknowledgement") + report())
        self.assertEqual(r.returncode, 0, r.stdout)
        for row, said in (("| overlap | docs | - | works | works |", "names no test"), ("| overlap | docs | a.test.js | not run | works |", "Before the fix"),
                          ("| overlap | docs | a.test.js | works | probably |", "After the fix"), ("| overlap | docs | a.test.js | works |", "has 4 cells")):
            self.assertIn(said, self.check(bug("with a model of the broker", WAY, row) + report()).stdout, row)
        r = self.check(bug("with a model of the broker", WAY, "| loses the message | guess | - | - | not covered: the broker keeps it on disk |") + report())
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_a_way_the_fix_gets_wrong_is_no_go(self):
        for before, after in (("works", "fails: 4 left, expected 7"), ("fails: 4", "fails: 4"), ("works", "not covered: rare")):
            text = bug("with a model of the broker", WAY, f"| overlap | docs | a.test.js | {before} | {after} |")
            self.assertIn("the fix is wrong for a way", self.check(text + report()).stdout, after)
            r = self.check(text + report(verdict="NO-GO"))
            self.assertEqual(r.returncode, 0, r.stdout)

    def test_story_commit_must_be_on_the_branch(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()
            git("init", "-q", "-b", "main")
            git("commit", "-q", "--allow-empty", "-m", "base")
            old = git("rev-parse", "--short", "HEAD")
            git("switch", "-q", "-c", "feat")
            git("commit", "-q", "--allow-empty", "-m", "work")
            new = git("rev-parse", "--short", "HEAD")
            for sha, bad in ((new, False), (old, True), ("deadbee", True)):
                r = self.run_check(story(f"| staff | a.spec.ts | expected staff, got undefined | {sha} |"), d, "--base", "main")
                self.assertEqual("is not on this branch" in r.stdout, bad, r.stdout)

    def test_failing_check_needs_no_go(self):
        for result in ("FAIL: compiler error, exit 1", "**FAIL** 1 new failing test", "NOT RUN: restore failed",
                       "thất bại: 1 test mới fail", "Lỗi compile, exit 1", "không chạy được: thiếu SDK",
                       "skipped, suite did not run", "could not run: missing SDK", "0 tests ran", "suite not executed",
                       "that bai: 1 test", "khong chay duoc", "bỏ qua: thiếu môi trường"):
            r = self.check(report(result=result))
            self.assertIn("required check failed or did not run but verdict is GO", r.stdout, result)
            self.assertEqual(self.check(report(verdict="NO-GO", result=result)).returncode, 0, result)
        for result in ("12 passed, 3 failed (2 known failures, 1 new failure)", "PASS: 3 failed, 2 known", "PASS: exit 1"):
            self.assertIn("did not run but verdict is GO", self.check(report(result=result)).stdout, result)
        for result in ("PASS: 40 tests, 2 known baseline failures", "PASS, 0 lỗi", "none: no skips added", "12 passed, 0 failed",
                       "PASS: 40 passed, 2 skipped", "PASS, 2 skipped (marked skip in baseline)",
                       "PASS: 38 passed, 2 failed, 2 known (baseline)", "PASS: exit 1, 2 known baseline failures",
                       "PASS: 342 passed, 12 new tests green"):
            self.assertEqual(self.check(report(result=result)).returncode, 0, result)

    def test_gate_holds_against_layout_tricks(self):
        open_blocker = "| blocker | 90 | src/pay.ts:12 | Severity: total is negative when qty is 0 | — | open |"
        self.assertIn("open certain blocker but verdict is GO", self.check(report(open_blocker)).stdout)
        counted = report("| blocker | 90 | src/pay.ts:12 | total is negative | — | open |").replace(
            "### Certain findings", "### Certain findings (1)")
        self.assertIn("open certain blocker but verdict is GO", self.check(counted).stdout)
        step = report(result="FAIL: build").replace("## Commands run", "## Commands run (step 1)")
        self.assertIn("did not run but verdict is GO", self.check(step).stdout)
        for result in ("12 passed, 3 failed", "exit 1", "PASS: 12 passed, 3 failed", "PASS (exit code 2)"):
            self.assertIn("did not run but verdict is GO", self.check(report(result=result)).stdout, result)
        empty = report().replace("| make check | PASS: 12 tests |\n", "")
        self.assertIn("Commands run lists no check", self.check(empty).stdout)

    def test_verdict_left_as_the_template_fails(self):
        for line in ("GO | NO-GO (from open **certain** blockers and checks that FAIL or did NOT RUN)", "GO or NO-GO"):
            self.assertIn("still has the template's choices", self.check(report(verdict=line)).stdout, line)
        for line in ("**NO-GO**", "GO (no open certain blocker)"):
            self.assertNotIn("template's choices", self.check(report(verdict=line)).stdout, line)

    def test_depth_lowered_for_cost_fails(self):
        for reason in ("one reviewer to save cost", "self — tiết kiệm token", "one: cheaper than four", "self, within budget",
                       "one, rẻ hơn"):
            r = self.check(report().replace("one — reason: small diff: 1 file, 3 lines", reason))
            self.assertIn("justified by cost", r.stdout, reason)

    def test_uncommitted_changes_forbid_go(self):
        tree = report().replace("- Depth:", "- Tree: uncommitted: src/pay.ts\n- Depth:")
        self.assertIn("the checks did not run on HEAD", self.check(tree).stdout)
        self.assertEqual(self.check(tree.replace("Verdict: GO", "Verdict: NO-GO")).returncode, 0)
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            pathlib.Path(d, "pay.ts").write_text("fixed but not committed\n")
            pathlib.Path(d, ".dev-kit").mkdir()
            pathlib.Path(d, ".dev-kit", "notes.md").write_text("kit output\n")
            r = self.run_check(report(), d)
            self.assertIn("uncommitted changes outside .dev-kit/ (pay.ts)", r.stdout)
            pathlib.Path(d, "pay.ts").unlink()
            self.assertEqual(self.run_check(report(), d).returncode, 0, "the report itself and .dev-kit/ do not count")

    def test_fixed_later_keeps_the_blocker_open(self):
        for status in ("fixed (will do)", "fixed later", "fixed — chưa commit"):
            r = self.check(report(f"| blocker | 90 | src/pay.ts:12 | total is negative | — | {status} |"))
            self.assertIn("open certain blocker but verdict is GO", r.stdout, status)
        for status in ("fixed", "fixed (a1b2c3d)"):
            r = self.check(report(f"| blocker | 90 | src/pay.ts:12 | total is negative | — | {status} |"))
            self.assertEqual(r.returncode, 0, status + r.stdout)

    def test_missing_tests_without_rule_is_not_certain(self):
        r = self.check(report("| major | 90 | src/pay.ts:12 | refund path is untested | — | open |"))
        self.assertIn("'missing tests' reported as certain without a rule", r.stdout)

    def test_unknown_standard_file_fails(self):
        r = self.check(report("| major | 90 | src/pay.ts:12 | total is negative | coding/no-such-file | open |"))
        self.assertIn("rule id 'coding/no-such-file' not found", r.stdout)

    def test_graph_line_when_the_repo_has_a_graph(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            pathlib.Path(d, ".dev-kit", "graph").mkdir(parents=True)
            pathlib.Path(d, ".dev-kit", "graph", "graph.json").touch()
            for line in ("no code graph", "used the graph, looks fine", "graph review failed:"):
                self.assertIn("Graph line is not", self.run_check(report().replace("no code graph", line), d).stdout, line)
            for line in ("graph review: 3 changed functions in 1 files, 0 not named by any test", "`graph review failed: exit 3`"):
                self.assertEqual(self.run_check(report().replace("no code graph", line), d).returncode, 0, line)

    def test_no_graph_in_a_worktree_whose_main_checkout_has_an_older_index(self):
        with tempfile.TemporaryDirectory() as d:
            main, tree = pathlib.Path(d, "main"), pathlib.Path(d, "tree")
            git = ["git", "-C", str(main), "-c", "user.name=t", "-c", "user.email=t@t"]
            subprocess.run(["git", "init", "-q", str(main)], check=True)
            subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
            subprocess.run([*git, "worktree", "add", "-q", str(tree)], check=True, capture_output=True)
            self.assertEqual(self.run_check(report(), tree).returncode, 0)
            (main / ".code-review-graph").mkdir()
            self.assertIn("Graph line is not", self.run_check(report(), tree).stdout)

    def test_baseline_entry_needs_proof_from_the_base_run(self):
        with tempfile.TemporaryDirectory() as d:
            git = ["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t"]
            subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
            subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "x"], check=True)
            sha = subprocess.run([*git, "rev-parse", "--short", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
            kit = pathlib.Path(d, ".dev-kit")
            kit.mkdir()

            def out(entry, *args):
                (kit / "baseline.md").write_text(f"## Failing tests\n- old one\n\n## Also failing on the base branch\n{entry}\n", encoding="utf-8")
                return self.run_check(report(), d, *args).stdout

            says = "lists a test as failing on the base branch"
            self.assertNotIn(says, out("- none"))
            self.assertIn("names neither", out("- Cart adds tax\n\n> 1 above: seen in 5 of 29 runs"))
            self.assertIn("has no .dev-kit/base-test-", out(f"- Cart adds tax — 2026-12-27, base {sha}", "--base", "main"))
            self.assertNotIn(says, out("- Cart adds tax — 2026-01-02, base deadbee", "--base", "main"))  # an older base, its log is gone
            log = kit / f"base-test-{sha}.log"
            for text, ok in (("Chrome 1 (Mac) Cart adds tax \x1b[31mFAILED\x1b[39m", True), ("  ● Cart › adds tax", True), ("  ✕ adds tax (3 ms)", True),
                             ("  ✓ adds tax (3 ms)", False), ("cart.py::adds_tax PASSED", False), ("all good", False)):
                log.write_text(text + "\n", encoding="utf-8")
                self.assertEqual(says not in out(f"- Cart › adds tax — 2026-12-27, base {sha}"), ok, text)
            self.assertNotIn(says, out("- Cart › adds tax — 2026-12-27, accepted by the user"))

    def test_ui_check_line(self):
        for ui in ("", "- UI check: ", "- UI check: <how it was opened; …>", "- UI check: not run"):
            self.assertIn("UI check", self.check(story(ROW, ui=ui)).stdout, ui)
        for ui in ("- UI check: not run: needs the host app", "- **UI check:** ng serve; hovered a record, popup opened", "- UI check: no screen changed"):
            r = self.check(story(ROW, ui=ui))
            self.assertEqual(r.returncode, 0, ui + r.stdout)
        self.assertNotIn("UI check", self.check(report()).stdout)  # other controllers' reports

    def test_shared_code_line(self):
        for line in ("", "- Shared code (dk:story-runner): ", "- Shared code (dk:story-runner): <reused: names; own: …>"):
            self.assertIn("Shared code", self.check(story(ROW, shared=line)).stdout, line)
        for line in ("- Shared code (dk:story-runner): reused: NumberInput", "- **Shared code:** own: digits.ts — searched 'numeric', none"):
            r = self.check(story(ROW, shared=line))
            self.assertEqual(r.returncode, 0, line + r.stdout)
        self.assertNotIn("Shared code", self.check(report()).stdout)  # other controllers' reports

    def test_no_screen_changed_is_compared_with_the_diff(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
            git("init", "-q", "-b", "main")
            git("commit", "--allow-empty", "-m", "x")
            git("switch", "-c", "f")
            for name, hit in (("a.service.ts", False), ("a.stories.tsx", False), ("a.component.html", True)):
                pathlib.Path(d, name).write_text("x")
                git("add", name)
                git("commit", "-m", name)
                out = self.run_check(story(ROW), d, "--base", "main").stdout
                self.assertEqual("the diff has a.component.html" in out, hit, name)
            out = self.run_check(story(ROW, ui="- UI check: no screen changed: only a comment in the template"), d, "--base", "main").stdout
            self.assertNotIn("UI check", out)

    def test_file_without_extension_is_located(self):
        r = self.check(report(suspect="| minor | 60 | Makefile:12 | check target skips lint | — |"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_report_without_finding_sections_fails(self):
        r = self.check(report().split("### Certain findings")[0])
        self.assertIn("missing section 'Certain findings'", r.stdout)
        self.assertIn("missing section 'Suspect findings'", r.stdout)

    def test_unknown_item_of_a_real_standard_fails(self):
        r = self.check(report("| major | 90 | src/pay.ts:12 | total is negative | coding/review-basics#C99 | open |"))
        self.assertIn("coding/review-basics has no item C99", r.stdout)

    def test_known_item_of_a_real_standard_passes(self):
        r = self.check(report("| major | 90 | src/pay.ts:12 | error swallowed | coding/review-basics#C1 | open |"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_suspect_without_confidence_fails(self):
        r = self.check(report(suspect="| minor | high | src/pay.ts:12 | x | — |"))
        self.assertIn("suspect finding without confidence", r.stdout)

    def test_confidence_above_100_fails(self):
        r = self.check(report("| major | 999 | src/pay.ts:12 | x | — | open |"))
        self.assertIn("confidence 999 > 100", r.stdout)

    def test_finding_without_any_file_fails(self):
        r = self.check(report(suspect="| major | 60 | payment logic | rounding differs | — |"))
        self.assertIn("without a file:line location", r.stdout)

    def test_finding_with_file_but_no_line_fails(self):
        r = self.check(report("| minor | 85 | src/pay.ts | duplicated branch | — | open |"))
        self.assertIn("without a file:line location", r.stdout)

    def test_unfixed_blocker_with_go_fails(self):
        r = self.check(report("| blocker | 90 | src/pay.ts:12 | total is negative | — | unfixed |"))
        self.assertIn("open certain blocker but verdict is GO", r.stdout)

    def test_fixed_in_finding_text_does_not_close_blocker(self):
        r = self.check(report("| blocker | 90 | src/buf.c:7 | fixed-size buffer overflows on long names | — | open |"))
        self.assertIn("open certain blocker but verdict is GO", r.stdout)

    def test_open_blocker_with_no_go_passes(self):
        r = self.check(report("| blocker | 90 | src/pay.ts:12 | total is negative | — | open |", verdict="NO-GO"))
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_row_with_missing_status_cell_fails(self):
        r = self.check(report("| major | 85 | src/pay.ts:12 | total is negative | — |"))
        self.assertIn("row has 5 cells, the template has 6", r.stdout)

    def test_unknown_severity_fails(self):
        r = self.check(report(suspect="| critical | 60 | src/pay.ts:12 | total is negative | — |"))
        self.assertIn("is not blocker / major / minor", r.stdout)

    def test_unknown_status_fails(self):
        r = self.check(report("| major | 85 | src/pay.ts:12 | total is negative | — | done |"))
        self.assertIn("Status is not fixed / open / pushed back", r.stdout)

    def test_route_folders_and_deleted_files_are_in_the_diff(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                return subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                      check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()
            git("init", "-q", "-b", "main")
            route = pathlib.Path(d, "app", "[id]")
            route.mkdir(parents=True)
            (route / "page.tsx").write_text("x\n")
            pathlib.Path(d, "old.ts").write_text("".join(f"line {i}\n" for i in range(1, 21)))
            git("add", ".")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "feature")
            pathlib.Path(d, "old.ts").unlink()
            (route / "page.tsx").write_text("y\n")
            git("commit", "-qam", "drop old.ts, change the route")
            diff = f"- Diff: {git('merge-base', 'main', 'HEAD')[:7]}...{git('rev-parse', 'HEAD')[:7]}"
            for loc in ("app/[id]/page.tsx:1", "(app/[id]/page.tsx:1)", "old.ts:12"):
                r = self.run_check(report(suspect=f"| minor | 60 | {loc} | x | — |", diff=diff), d, "--base", "main")
                self.assertEqual(r.returncode, 0, f"{loc}: {r.stdout}")

    def test_self_review_only_for_a_small_diff(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()

            def checked(depth, **files):
                for name, lines in files.items():
                    (pathlib.Path(d) / f"{name}.ts").write_text("x\n" * lines)
                    git("add", f"{name}.ts")
                if files:
                    git("commit", "-qm", "x")
                diff = f"- Diff: {git('merge-base', 'main', 'HEAD')[:7]}...{git('rev-parse', 'HEAD')[:7]}"
                return self.run_check(report(diff=diff).replace("Depth: one — reason: small diff: 1 file, 3 lines", f"Depth: {depth}"), d, "--base", "main").stdout
            git("init", "-q", "-b", "main")
            (pathlib.Path(d) / ".gitignore").write_text("report.md\n")
            git("add", ".gitignore")
            git("commit", "-qm", "x")
            git("switch", "-qc", "work")
            def depth(ref="main"):
                return subprocess.run([sys.executable, str(SCRIPT), "--depth", ref], cwd=d, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(checked("self — reason: small diff", a=20, b=29), "OK\n")
            self.assertIn("2 files, 49 changed lines → self-review is enough", depth().stdout)
            self.assertIn("2 files and 50 changed lines", checked("self — reason: small diff", b=30))
            self.assertIn("reviewer subagents are required", depth().stdout)
            self.assertNotEqual(depth("nope").returncode, 0)
            self.assertIn("3 files", checked("self-review — reason: user-facing text", c=1))
            self.assertEqual(checked("self — reason: asked by the user"), "OK\n")
            self.assertEqual(checked("one — reason: 3 files"), "OK\n")

    def test_base_checks_cited_line_against_diff(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                return subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                      check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()
            git("init", "-q", "-b", "main")
            src = pathlib.Path(d, "pay.ts")
            src.write_text("".join(f"line {i}\n" for i in range(1, 41)))
            git("add", ".")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "feature")
            src.write_text(src.read_text().replace("line 30\n", "changed\n"))
            git("commit", "-qam", "change")
            diff = f"- Diff: {git('merge-base', 'main', 'HEAD')[:7]}...{git('rev-parse', 'HEAD')[:7]}"
            inside = self.run_check(report(suspect="| minor | 60 | pay.ts:30 | x | — |", diff=diff), d, "--base", "main")
            self.assertEqual(inside.returncode, 0, inside.stdout)
            outside = self.run_check(report(suspect="| minor | 60 | pay.ts:3 | x | — |", diff=diff), d, "--base", "main")
            self.assertIn("outside the changed lines", outside.stdout)
            for sub in ("lib", "app"):
                pathlib.Path(d, sub).mkdir()
                pathlib.Path(d, sub, "util.ts").write_text("x\n")
            git("add", ".")
            git("commit", "-qm", "more")
            diff2 = f"- Diff: {git('merge-base', 'main', 'HEAD')[:7]}...{git('rev-parse', 'HEAD')[:7]}"
            suffix = self.run_check(report(suspect="| minor | 60 | xpay.ts:30 | x | — |", diff=diff2), d, "--base", "main")
            self.assertIn("outside the changed lines", suffix.stdout)  # pay.ts is not a path segment of xpay.ts
            bare = self.run_check(report(suspect="| minor | 60 | util.ts:1 | x | — |", diff=diff2), d, "--base", "main")
            self.assertIn("matches several changed files", bare.stdout)
            full = self.run_check(report(suspect="| minor | 60 | lib/util.ts:1 | x | — |", diff=diff2), d, "--base", "main")
            self.assertEqual(full.returncode, 0, full.stdout)
            git("reset", "-q", "--hard", "HEAD~1")
            no_diff = self.run_check(report(suspect="| minor | 60 | pay.ts:30 | x | — |"), d, "--base", "main")
            self.assertIn("lacks 'Diff:'", no_diff.stdout)
            pathlib.Path(d, ".dev-kit").mkdir()
            pathlib.Path(d, ".dev-kit", "report.md").write_text("report\n")
            git("add", ".dev-kit")
            git("commit", "-qm", "the report itself")
            kit_only = self.run_check(report(suspect="| minor | 60 | pay.ts:30 | x | — |", diff=diff), d, "--base", "main")
            self.assertEqual(kit_only.returncode, 0, kit_only.stdout)
            src.write_text(src.read_text() + "later\n")
            git("commit", "-qam", "after the review")
            stale = self.run_check(report(suspect="| minor | 60 | pay.ts:30 | x | — |", diff=diff), d, "--base", "main")
            self.assertIn("does not match the repo now", stale.stdout)
            git("checkout", "-q", "main")
            git("merge", "-q", "feature")
            merged = self.run_check(report(diff=f"- Diff: {git('rev-parse', 'HEAD')[:7]}...{git('rev-parse', 'HEAD')[:7]}"),
                                    d, "--base", "main")
            self.assertIn("empty diff has no review", merged.stdout)

    def test_fix_of_a_blocker_or_major_is_read_by_a_reviewer(self):
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                return subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a],
                                      check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()
            git("init", "-q", "-b", "main")
            git("commit", "-q", "--allow-empty", "-m", "base")
            git("switch", "-q", "-c", "feature")
            shas = []
            for i in range(3):  # the work, a fix the second review read, a fix nobody read
                pathlib.Path(d, "pay.ts").write_text(f"v{i}\n")
                git("add", ".")
                git("commit", "-qm", f"c{i}")
                shas.append(git("rev-parse", "--short", "HEAD"))
            work, read, unread = shas

            def out(status, last=read, severity="major", verdict="GO", extra=""):
                diff = f"- Diff: {git('rev-parse', '--short', 'main')}...{unread}"
                diff += f"\n- Last review: {last}" if last is not None else "\n- Last review:"
                rows = f"| {severity} | 90 | pay.ts:1 | total is negative | — | {status} |{extra}"
                return self.run_check(report(rows, diff=diff, verdict=verdict), d, "--base", "main").stdout
            self.assertEqual(out(f"fixed {read}").strip(), "OK")
            for severity in ("major", "blocker"):
                self.assertIn("came after the last review", out(f"fixed {unread}", severity=severity))
                self.assertIn("came after the last review", out(f"fixed {read}, {unread}", severity=severity))
            self.assertEqual(out(f"fixed {unread}", last=unread).strip(), "OK")
            self.assertEqual(out(f"fixed {unread}", severity="minor").strip(), "OK", "a minor fix needs no second review")
            self.assertEqual(out("open").strip(), "OK", "a major left open does not block")
            open_blocker = "\n| blocker | 90 | pay.ts:1 | loses the order | — | open |"
            self.assertEqual(out(f"fixed {unread}", verdict="NO-GO", extra=open_blocker).strip(), "OK", "NO-GO claims nothing about the fixes")
            self.assertIn("names no commit", out("fixed"))
            self.assertEqual(out("fixed, no commit: keys listed in the PR body").strip(), "OK")
            self.assertIn("fix deadbee is not a commit", out("fixed deadbee"))
            self.assertIn("Last review deadbee is not a commit", out(f"fixed {work}", last="deadbee"))
            self.assertIn("Last review line names no commit", out(f"fixed {work}", last=None))
            missing = report(diff=f"- Diff: {git('rev-parse', '--short', 'main')}...{unread}").replace("- Last review:", "- Reviewed:")
            self.assertIn("lacks 'Last review:'", self.run_check(missing, d, "--base", "main").stdout)


    def test_a_finding_may_not_vanish_after_a_rejection(self):
        gap = "| minor | 85 | src/field.spec.ts:45 | Limits of the custom inputs had no test | {} | fixed |"
        bug = "| major | 90 | src/pay.ts:12 | total is negative when qty is 0 | — | fixed |"
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)

            def out(certain="", suspect=""):
                return self.run_check(report(certain, suspect), d).stdout
            git("init", "-q")
            git("commit", "-q", "--allow-empty", "-m", "base")
            rejected = f"{gap.format('—')}\n{bug}"
            self.assertIn("do not delete it", out(rejected))
            for _ in range(2):  # asking again does not wear it out
                r = out(bug)
                self.assertIn("is gone now", r)
                self.assertIn("src/field.spec.ts:45 | Limits of the custom inputs had no test", r)
            self.assertEqual(out(f"{gap.format('spec rule 9')}\n{bug}").strip(), "OK", "the rule was added")
            self.assertEqual(out(bug).strip(), "OK", "a report that passed ends the list")
            out(rejected)
            moved = "| minor | 70 | src/field.spec.ts:51 | The custom inputs have limits that had no test | — |"
            self.assertEqual(out(bug, moved).strip(), "OK", "moved to suspect, new line and wording")
            out(rejected)
            git("commit", "-q", "--allow-empty", "-m", "next")
            self.assertEqual(out(bug).strip(), "OK", "a new commit is a new review")
            weak = "| minor | 40 | src/pay.ts:30 | the name may be unclear | — |"
            self.assertIn("drop it", out(bug, weak))
            self.assertEqual(out(bug).strip(), "OK", "the script asked to drop it")


if __name__ == "__main__":
    unittest.main()
