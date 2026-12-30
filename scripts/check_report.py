"""Machine-check a pre-pr-check report against rules R1/C2.
Usage: python3 check_report.py <report.md> [--base <branch>]
       python3 check_report.py --depth <branch>    before the review: the size of the diff and the least depth rule C2 allows
Every finding, certain or suspect, must give a file:line location (rule R1: located). Rows follow the template:
certain = Severity | Conf. | file:line | Finding | Rule | Status, suspect = the same without Status;
Severity is blocker / major / minor (rule S1), Status is fixed / open / pushed back.
With --base (run inside a repo): the Review setup Diff line must name the merge base and HEAD the report was written for
(`<merge-base sha>...<HEAD sha>`, short SHAs allowed), and they must match the repo now; commits after it that change only
.dev-kit/ (the kit's own output, such as the report) are allowed. Every finding must point to a file in the diff, and at least one
cited line must be inside or next to (±5 lines) the changed code; otherwise it is pre-existing code, which R1 says not to flag → drop it.
A bare file name that matches several changed files FAILs: give its path from the repo root.
Run from inside a repo that has a code graph, or a worktree whose main checkout has one: the Graph line must be the first line of
`graph.py review` ("graph review: N changed functions …" or "graph review failed: <error>"), not "no code graph" (rule G1).
A "certain" finding that cites no rule (an id that really exists in the kit/team/project standards, or a specific place in a spec; R1–R7 do not count)
and is about a missing test or only points at a test file: Do not flag (R1) → move to suspect; keep it only if it clearly says the existing test is wrong.
A rule id cited in the certain tier must exist in a standards file (rule T1, R7), and `file#ID` must name an item of that file; an id that is not found FAILs.
The Certain findings, Suspect findings and Commands run sections must be present (an empty table is fine); every finding has a confidence 0–100.
Section headings may carry extra text ("### Certain findings (1)"); a table's header row is the row above its |---| line.
A certain blocker is open unless its Status cell says "fixed" (not "fixed later", "fixed (will do)"); an open blocker needs Verdict NO-GO. Commands run lists at least one
check. A row fails when its Result starts with FAIL, NOT RUN or SKIP (or the Vietnamese thất bại / lỗi / không chạy / chưa chạy /
bỏ qua, with or without accents), or says anywhere that it did not run ("could not run", "not executed", "0 tests ran"), names a
new failure ("1 new failure"), or names more failures than it names known / baseline ones ("3 failed (2 known)"); a non-zero exit
fails unless known failures explain it.
With --base, Review setup names the commit the last review read ("Last review: <sha>"). GO FAILs when a certain blocker or major is
"fixed" in a commit after it, or without naming a commit: nobody but its author read that fix. A fix outside the code (a list in the
report, a PR text) says "fixed, no commit: <what>".
Uncommitted changes outside .dev-kit/ (the Tree line says "uncommitted", or git status shows them now) mean the checks ran on
something other than HEAD: GO FAILs, and NO-GO is allowed for that reason alone.
A failing row needs Verdict NO-GO: a failing required check gates on its own, findings or not.
The Review section says how the acceptance criteria stand ("Criteria: all met …", "not met: …", "not checked: …" or "none: …"). "not met" needs a
certain blocker that is open (rule S1), and so Verdict NO-GO.
The Verdict line must name one verdict: the template's "GO | NO-GO" left as written FAILs.
A dk:story-runner report (its Controller line, or any report with a "Test first" section) needs the Test first table: Behaviour |
Test | Red: what failed before the code | Commit. The red cell quotes the failure: "yes" or "failed" alone FAILs, and so does a
compile error alone, which shows no behaviour. The commit is a SHA, with --base one of the branch. No row at all needs a reason on
the "Without a test first" line. The table shows what the agent wrote down, not the order it worked in.
It also needs the "UI check:" line under Tests: what was done on the screen, "not run: <reason>" or "no screen changed"; with --base the
last one FAILs when the diff changes files that draw a screen. And it needs the "Shared code:" line: what was reused, what is its own and why, or
"nothing of that kind was needed".
A dk:bug-fixer report (its Controller line, or any report with a "Reproduction" section) says "Reproduced: in the real thing" or "with a model of
<what cannot run here>". A model needs the table How it may behave | Source | Test | Before the fix | After the fix with at least 2 rows, or a
reason on the "Only one way" line; Before is works / fails, After is works / fails / not covered: <reason>. A way that fails after the fix needs
Verdict NO-GO.
A test under "## Also failing on the base branch" in .dev-kit/baseline.md needs proof (rule B1): "accepted by the user" on its line, or
"base <short SHA>" with that test failing in .dev-kit/base-test-<short SHA>.log, the output of the one run on the base branch.
With --base, "Depth: self" FAILs when the diff is larger than rule C2 allows (2 files, under 50 changed lines), unless the line says the user
asked for it.
With --base, an empty diff (HEAD is the merge base) FAILs: nothing was reviewed, so there is no verdict to give.
Prints each violation; exits 1 if there are violations, 0 if the report passes.
A finding may not vanish between a rejected report and the next check at the same HEAD, unless this script said to drop it.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

import graph as graph_tool
import home as dk_home

sys.stdout.reconfigure(encoding="utf-8")  # messages quote the report and standards (≥, —, Vietnamese); Windows pipes are cp1252

args = sys.argv[1:]
base = None
if "--base" in args:
    i = args.index("--base")
    base = args[i + 1]
    del args[i:i + 2]
SELF_FILES, SELF_LINES = 2, 50  # rule C2: a small diff has at most 2 files and under 50 changed lines


def diff_size(ref):
    """(files, added + deleted lines) of the branch, without the kit's own output."""
    r = subprocess.run(["git", "diff", "--numstat", f"{ref}...HEAD"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"git diff {ref}...HEAD failed: {r.stderr.strip()[:200]}")
    rows = [row.split("\t", 2) for row in r.stdout.splitlines()]
    rows = [row for row in rows if not row[2].startswith(".dev-kit/")]
    return len(rows), sum(int(n) for row in rows for n in row[:2] if n.isdigit())  # "-" for a binary file


if args[:1] == ["--depth"] and len(args) == 2:
    n_files, n_lines = diff_size(args[1])
    small = n_files <= SELF_FILES and n_lines < SELF_LINES
    print(f"review depth (rule C2): {n_files} files, {n_lines} changed lines → "
          + ("self-review is enough" if small else "NOT a small diff: reviewer subagents are required, self-review will be rejected")
          + "; four reviewers if it touches auth/permissions, secrets, personal or health data, migrations or config/env")
    sys.exit(0)
text = open(args[0], encoding="utf-8").read()
problems = []
root = pathlib.Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or ".")


def standard_ids():
    """Ids in the frontmatter of kit standards (dev-kit/standards), project standards (.dev-kit/standards) and team standards (standards.team,
    else those of the home), each with the item IDs its lines define ("- C1 When …")."""
    own = dk_home.settings_root(root) or root  # the same files as list_standards.py
    dirs = [pathlib.Path(__file__).resolve().parent.parent / "standards", own / ".dev-kit" / "standards"]
    cfg = own / ".dev-kit" / "config.yml"
    if cfg.is_file():
        m = re.search(r"^\s+team:\s*[\"']?([^\"'#\n]*?)[\"']?\s*(#.*)?$", cfg.read_text(encoding="utf-8"), re.M)
        if m and m.group(1).strip():
            dirs.append(own / os.path.expanduser(m.group(1).strip()))
    if len(dirs) == 2:
        dirs += [d for d in dk_home.standards(root)[:1] if d]
    ids = {}
    for d in dirs:
        for f in d.rglob("*.md") if d.is_dir() else []:
            body = f.read_text(encoding="utf-8", errors="ignore")
            m = re.search(r"^id:\s*(\S+)", body, re.M)
            if m:
                ids.setdefault(m.group(1), set()).update(re.findall(r"^- ([A-Z]{1,3}\d+) ", body, re.M))
    return ids



def section(title):
    m = re.search(rf"^###? {re.escape(title)}[^\n]*\n(.*?)(?=^###? |\Z)", text, re.S | re.M)
    return m.group(1) if m else None


def rows(block):
    out = []
    lines = (block or "").splitlines()
    for i, line in enumerate(lines):
        header = i + 1 < len(lines) and re.match(r"^\|\s*:?-", lines[i + 1])
        if line.startswith("|") and not re.match(r"^\|\s*:?-", line) and not header:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if any(cells) and cells[0] not in ("—", "-", "none", ""):
                out.append(cells)
    return out


def conf(cells):
    m = re.search(r"\d+", cells[1]) if len(cells) > 1 else None
    return int(m.group()) if m else None


setup = section("Review setup (required)") or section("Review setup")
if not setup:
    problems.append("missing section 'Review setup'")
else:
    for key in ("Depth:", "Graph:", "Standards applied:") + (("Diff:", "Last review:") if base else ()):
        if key not in setup:
            problems.append(f"Review setup lacks '{key}'")
    # Reports may be written in the user's language: keep non-English alternatives (Vietnamese) in these patterns.
    if re.search(r"Depth:.*(cost|cheap|sav(e|ing)|budget|expensive|tiết kiệm|rẻ|tốn|chi phí)", setup, re.I):
        problems.append("review depth justified by cost (rule C2 forbids lowering for cost)")
    depth = re.search(r"Depth:[\W_]*self[^\n]*", setup, re.I)
    if base and depth and not re.search(
            r"\b(asked|chosen|chose|requested|approved|accepted) by the user|\buser (asked|chose|requested|wants|approved|accepted)|người dùng (yêu cầu|chọn|đồng ý)|no subagent tool", depth.group(), re.I):
        files, lines = diff_size(base)
        if files > SELF_FILES or lines >= SELF_LINES:
            problems.append(f"Depth is self-review, but the diff has {files} files and {lines} changed lines: rule C2 allows it up to {SELF_FILES} files and "
                            f"under {SELF_LINES} lines. Rewording does not fix this: run the reviewers of step 3 now, merge their findings, then check again (only when the user chose this depth: write 'asked by the user')")
    graph = re.search(r"Graph:(.*)", setup)
    if graph and graph_tool.wanted() and not re.search(r"graph review: \d+ changed|graph review failed: \S", graph.group(1)):
        problems.append("Graph line is not the first line of `graph.py review --base <base>` although the repo has a code graph: run it and copy the line (rule G1)")
    diff_line = re.search(r"Diff:\s*`?([0-9a-f]{7,40})\.\.\.([0-9a-f]{7,40})", setup)
    if base and "Diff:" in setup:
        def sha(*a):
            return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()
        now = (sha("merge-base", base, "HEAD"), sha("rev-parse", "HEAD"))
        if now[0] == now[1]:
            problems.append(f"nothing between {base} and HEAD: an empty diff has no review and no verdict (already merged, or on {base} itself?)")
        if not diff_line:
            problems.append("Review setup Diff line is not '<merge-base sha>...<HEAD sha>'")
        elif not (now[0].startswith(diff_line.group(1)) and (now[1].startswith(diff_line.group(2)) or (
                subprocess.run(["git", "merge-base", "--is-ancestor", diff_line.group(2), "HEAD"]).returncode == 0
                and all(f.startswith(".dev-kit/") for f in sha("diff", "--name-only", diff_line.group(2), "HEAD").splitlines())))):
            problems.append(f"Review setup Diff {diff_line.group(1)}...{diff_line.group(2)} does not match the repo now "
                            f"({now[0][:12]}...{now[1][:12]}): review the current diff and update the report")

for title in ("Certain findings", "Suspect findings", "Commands run"):
    if not re.search(rf"^###? {title}", text, re.M):
        problems.append(f"missing section '{title}' (keep the heading; an empty table is fine)")
certain = rows(section("Certain findings"))
suspect = rows(section("Suspect findings (do not block)") or section("Suspect findings"))
test_gap = re.compile(r"\b(untested|no tests?|missing tests?|not tested|test coverage|thiếu test|chưa có test)\b", re.I)
test_file = re.compile(r"[._](spec|test)s?\.\w+$|(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+\.py$")
broken_test = re.compile(r"\bpass(es|ed)?\s+(vacuously|even|regardless|always|when|without)|\bstill pass|\bvacuous|always (passes|green)"
                         r"|never fails|never asserts?|(does not|doesn't|do not) assert|asserts? nothing|accepts any", re.I)
# A path with an extension, or any path:line (Makefile:12); route folders such as app/[id]/, (group)/, +page, $id are paths too.
LOC = r"([\w./@$+~()\[\]-]+\.[A-Za-z]{1,5}|[\w./@$+~()\[\]-]*[A-Za-z][\w./@$+~()\[\]-]*(?=:\d))(?::(\d+))?"


def locs(cell):
    """(path, line) pairs in a location cell; a bracket that only wraps the location, as in (src/a.ts:3), is not part of it."""
    out = []
    for f, ln in re.findall(LOC, cell):
        for o, c in ("()", "[]"):
            if f.startswith(o) and f.count(o) > f.count(c):
                f = f[1:]
            if f.endswith(c) and f.count(c) > f.count(o):
                f = f[:-1]
        out.append((f, ln))
    return out


known_ids = standard_ids()
may_drop = []  # rows this script itself tells the agent to drop

for tier, rows_, cols in (("certain", certain, 6), ("suspect", suspect, 5)):
    for c in rows_:
        if len(c) != cols:
            problems.append(f"{tier} finding row has {len(c)} cells, the template has {cols}: {c}")
        if c[0].strip("*` ").lower() not in ("blocker", "major", "minor"):
            problems.append(f"{tier} finding severity '{c[0]}' is not blocker / major / minor (rule S1): {c}")
        if tier == "certain" and len(c) == cols and not (re.match(r"(fixed|open|pushed back)\b", c[5], re.I)):
            problems.append(f"certain finding Status is not fixed / open / pushed back: {c}")
        if not any(ln for _, ln in locs(c[2] if len(c) > 2 else "")):
            problems.append(f"{tier} finding without a file:line location (rule R1): {c}")
        v = conf(c)
        if v is None:
            problems.append(f"{tier} finding without confidence: {c}")
        elif v > 100:
            problems.append(f"{tier} finding with confidence {v} > 100: {c}")

for c in certain:
    v = conf(c)
    if v is not None and v < 80:
        problems.append(f"certain finding with confidence {v} < 80 (move to suspect): {c[2]}")
    # "Has a rule" = a real standards id (T1) other than finding-quality, or a specific place in a spec; R1–R7 are conditions for raising a finding.
    rule = c[4] if len(c) > 4 else ""
    tokens = [t.strip("`'\"") for t in re.split(r"[\s,;()]+", rule)]
    refs = [m.groups() for t in tokens if (m := re.fullmatch(r"([\w-]+/[\w-]+)(?:#([\w-]+))?", t))]
    cited = [x for x, _ in refs]
    for x, item in refs:
        if x not in known_ids:
            problems.append(f"rule id '{x}' not found in kit/team/project standards (rules T1, R7): {c[2]}")
        elif item and item not in known_ids[x]:
            problems.append(f"rule '{x}#{item}': {x} has no item {item} (rules T1, R7): {c[2]}")
    valid = [x for x in cited if x in known_ids and x != "review/finding-quality"]
    no_rule = not valid and not re.search(r"specs?/|\bspec\b.*(§|#|\d)", rule, re.I)
    files = [f for f, _ in locs(c[2] if len(c) > 2 else "")]
    if no_rule and test_gap.search(" ".join(c)):
        problems.append("'missing tests' reported as certain without a rule (Do not flag): when the reviewer named a spec or standards rule, write it in "
                        f"the Rule cell; otherwise move the row to suspect with confidence 50–79; do not delete it: {c[2]}")
    elif no_rule and files and all(test_file.search(f) for f in files) and not broken_test.search(" ".join(c[3:4])):
        problems.append("certain finding only on test files without a rule: missing coverage is Do not flag (move to suspect); "
                        f"a wrong test must say how it passes while the code is broken: {c[2]}")
for c in suspect:
    v = conf(c)
    if v is not None and v < 50:
        problems.append(f"suspect finding with confidence {v} < 50 (drop it): {c[2]}")
        may_drop.append(c)
    if v is not None and v >= 80:
        problems.append(f"suspect finding with confidence {v} ≥ 80 (move to certain): {c[2]}")

if base:
    diff = subprocess.run(["git", "diff", "-U0", f"{base}...HEAD"], capture_output=True, text=True).stdout
    changed = {}  # file -> list of (start, end) on the new side
    current = old = None
    for line in diff.splitlines():
        if line.startswith("--- "):
            old = line[6:] if line.startswith("--- a/") else None
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else None
            if current:
                changed.setdefault(current, [])
            elif old:  # a deleted file: every line it had was changed
                changed[old] = [(1, sys.maxsize)]
        m = re.match(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", line)
        if m and current:
            start, count = int(m.group(1)), int(m.group(2) or 1)
            changed[current].append((start, start + max(count, 1) - 1))
    for tier, rows_ in (("certain", certain), ("suspect", suspect)):
        for c in rows_:
            loc = c[2] if len(c) > 2 else ""
            refs = [(f, ln) for f, ln in locs(loc) if ln]
            if not refs:
                continue  # already reported as without a location
            ok, ambiguous = False, []
            for f, ln in refs:
                f = f.removeprefix("./")
                files = [f] if f in changed else [k for k in changed if k.endswith("/" + f) or f.endswith("/" + k)]  # whole segments
                if len(files) > 1:
                    ambiguous.append(f)
                    continue
                for k in files:
                    if any(a - 5 <= int(ln) <= b + 5 for a, b in changed[k]):
                        ok = True
            if ambiguous and not ok:
                problems.append(f"{tier} finding names a file that matches several changed files, give its path from the repo root: "
                                f"{', '.join(ambiguous)}")
            elif not ok:
                problems.append(f"{tier} finding points outside the changed lines: pre-existing code is Do not flag (rule R1), drop it: {loc}")
                may_drop.append(c)

controller = re.search(r"Controller:([^\n]*)", text)
# Files that draw a screen; .ts/.js logic is left out, since most of it changes nothing visible.
SCREEN = re.compile(r"\.(html|tsx|jsx|vue|svelte|astro|css|scss|sass|less|razor|cshtml|erb|blade\.php)$", re.I)
NOT_SCREEN = re.compile(r"[._](spec|test|stories)\.\w+$|^\.dev-kit/|(^|/)(tests?|__tests__|docs)/", re.I)
if section("Test first") is not None or (controller and re.search(r"dk:story-runner", controller.group(1))):
    ui = re.search(r"^\s*[-*]\s*\**UI check:?\**:?[ \t]*(.*)$", text, re.M | re.I)
    said = ui.group(1).strip() if ui else ""
    if not said or said.startswith("<how it was opened"):
        problems.append("the 'UI check:' line under Tests is missing or empty: use the changed screen (rules/ui-check.md), or write "
                        "'not run: <reason>' or 'no screen changed'")
    elif re.fullmatch(r"not run\W*", said, re.I):
        problems.append("UI check says 'not run' without a reason")
    elif base and re.fullmatch(r"no screen changed\W*", said, re.I):
        changed = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], capture_output=True, text=True).stdout.splitlines()
        screens = [f for f in changed if SCREEN.search(f) and not NOT_SCREEN.search(f)]
        if screens:
            problems.append(f"UI check says 'no screen changed' but the diff has {', '.join(screens[:3])}: use the screen, or add why "
                            "nothing visible changed")
    shared = re.search(r"^\s*[-*]\s*\**Shared code(?:\**[ \t]*\(dk:[\w-]+\))?\**:\**[ \t]*(.*)$", text, re.M | re.I)
    if not shared or not shared.group(1).strip() or shared.group(1).strip().startswith("<reused"):
        problems.append("the 'Shared code:' line under Tests is missing or empty: search for an existing component, directive or helper before "
                        "keeping a new one, then name what was reused or why yours is needed, or write 'nothing of that kind was needed'")
test_first = section("Test first")
if test_first is None and controller and re.search(r"dk:story-runner", controller.group(1)):
    problems.append("a dk:story-runner report has no 'Test first' table: one row per behaviour, with the failure seen before its code")
elif test_first is not None:
    cycles = rows(test_first)
    without = re.search(r"Without a test first:[ \t]*([^\n]*)", test_first)
    if not cycles and (not without or re.match(r"[\W_]*(none|no|n/a|không)?[\W_]*($|\()|.*<\w+>", without.group(1), re.I)):
        problems.append("the Test first table has no row and 'Without a test first' gives no reason")
    for c in cycles:
        if len(c) != 4:
            problems.append(f"Test first row has {len(c)} cells, the template has 4 (no | inside a cell): {c}")
            continue
        behaviour, test, red, commit = c
        if not re.search(r"\w", test) or re.match(r"[\W_]*(none|n/a|no|không)[\W_]*$", test, re.I):
            problems.append(f"Test first row names no test: {behaviour}")
        # What is left when the words that only claim a failure are gone; a real message still has words of its own.
        said = re.sub(r"<[^>]*>|\b(yes|no|n/a|red|fail(s|ed|ing|ure)?|tests?|not run|ok|có|đỏ|không chạy|thất bại|lỗi|as expected|before|the|code|\d+)\b", " ", red, flags=re.I)
        # A compile error proves the name is missing, not that the test checks the behaviour.
        compiled = re.search(r"\bTS\d{4}\b|cannot find (module|name)|failed to run|(does not|doesn't) exist on type|is not assignable", red, re.I)
        asserted = re.search(r"\b(received|got|but was|then)\b|\bto (be|equal|have|contain|throw)\b|assert|to(Be|Equal|Have)|nhận|\bbroke\b", red, re.I)
        if not re.search(r"\w{2,}", said):
            problems.append(f"Test first row says nothing about how the test failed before the code (quote the failure): {behaviour}")
        elif compiled and not asserted:
            problems.append(f"Test first row only shows that the code did not compile: add the type or an empty stub, then quote the failed "
                            f"assertion: {behaviour}")
        elif (re.search(r"\b(green|passe[ds]) (at once|immediately|on (the )?first)", red, re.I)
              and not re.search(r"\b(br(oke|eak|oken)|mutat|remov|revert|disabl|without)", red, re.I)):
            problems.append(f"Test first row was green at once and never seen failing: break the code it covers, quote the failure, restore it: {behaviour}")
        shas = re.findall(r"\b[0-9a-f]{7,40}\b", commit)
        if not shas:
            problems.append(f"Test first row names no commit (short SHA): {behaviour}")
        elif base:
            on_branch = subprocess.run(["git", "rev-list", f"{base}..HEAD"], capture_output=True, text=True).stdout.split()
            problems += [f"Test first row: commit {s} is not on this branch (rewritten since?): {behaviour}"
                         for s in shas if not any(full.startswith(s) for full in on_branch)]


WORKS, FAILS = re.compile(r"[\W_]*(works?|ok|pass(es|ed)?|đúng|chạy đúng|đạt)\b", re.I), re.compile(r"[\W_]*(fail(s|ed)?|wrong|breaks?|broken|sai|lỗi|hỏng)\b", re.I)
broken_after = []  # ways the real thing may behave that the fix gets wrong
reproduction = section("Reproduction")
if reproduction is None and controller and re.search(r"dk:bug-fixer", controller.group(1)):
    problems.append("a dk:bug-fixer report has no 'Reproduction' section: say whether the bug was reproduced in the real thing or with a model of it "
                    "(templates/report.md)")
elif reproduction is not None:
    how = re.search(r"^\s*[-*]\s*\**Reproduced:?\**:?[ \t]*(.*)$", reproduction, re.M | re.I)
    how = how.group(1).strip() if how else ""
    ways = rows(reproduction)
    if not re.search(r"\w", how) or "|" in how or re.search(r"model of\W*(<|$)", how):
        problems.append("Reproduction: the 'Reproduced:' line says neither 'in the real thing' nor 'with a model of <what cannot run here>' "
                        "(not a dk:bug-fixer report: delete the section)")
    elif re.search(r"\bmodel of\b", how, re.I):
        only = re.search(r"Only one way:[ \t]*([^\n]*)", reproduction, re.I)
        if len(ways) < 2 and (not only or re.match(r"[\W_]*(no|none|n/a|không)?[\W_]*$|.*<\w+", only.group(1), re.I)):
            problems.append("Reproduction: a model with fewer than 2 ways the real thing may behave: find the others that give the reported symptom or "
                            "are in use today, test each on the old and the new code, or say on the 'Only one way' line why there is no other")
    elif not re.search(r"\bin the real thing\b", how, re.I):
        problems.append(f"Reproduction: write 'in the real thing' or 'with a model of <what cannot run here>', not '{how[:60]}'")
    for c in ways:
        if len(c) != 5:
            problems.append(f"Reproduction row has {len(c)} cells, the template has 5 (no | inside a cell): {c}")
            continue
        way, _, test, before, after = c
        left_out = re.match(r"[\W_]*not covered\W+\w", after, re.I)
        if not left_out and (not re.search(r"\w", test) or re.match(r"[\W_]*(none|n/a|no|không)[\W_]*$", test, re.I)):
            problems.append(f"Reproduction row names no test: {way}")
        if not left_out and not (WORKS.match(before) or FAILS.match(before)):
            problems.append(f"Reproduction row: 'Before the fix' is not works / fails: run this test on the old code: {way}")
        if not (left_out or WORKS.match(after) or FAILS.match(after)):
            problems.append(f"Reproduction row: 'After the fix' is not works / fails / 'not covered: <reason>': {way}")
        if FAILS.match(after):
            broken_after.append(way)
        elif left_out and WORKS.match(before):
            broken_after.append(way)


def fixed(status):
    m = re.match(r"fixed\b(.*)", status, re.I)
    return bool(m) and not re.search(r"\b(will|later|todo|pending|next|not yet|sau|sẽ|chưa)\b", m.group(1), re.I)


blockers = [c for c in certain if c[0].strip("*` ").lower() == "blocker" and not (len(c) > 5 and fixed(c[5]))]
commands = rows(section("Commands run"))


def plain(s):
    return re.sub(r"[\W_]+", " ", re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", s)).strip().lower()


def git_ok(*a):
    return subprocess.run(["git", *a], capture_output=True).returncode == 0


def unread_fixes():
    """Fixes of certain blockers and majors that the last review did not read."""
    m = re.search(r"Last review:\s*`?([0-9a-f]{7,40})\b", setup or "")
    if not m:
        return ["Last review line names no commit: write the HEAD the last reviewer read"] if "Last review:" in (setup or "") else []
    last = m.group(1)
    if not git_ok("merge-base", "--is-ancestor", last, "HEAD"):
        return [f"Last review {last} is not a commit of this branch"]
    out = []
    for c in certain:
        if len(c) < 6 or c[0].strip("*` ").lower() == "minor" or not fixed(c[5]):
            continue
        shas = re.findall(r"\b[0-9a-f]{7,40}\b", c[5])
        if not shas and not re.search(r"\bno commit\W+\w", c[5], re.I):
            out.append(f"fixed {c[0]} names no commit (write 'fixed <short SHA>', or 'fixed, no commit: <what>'): {c[2]}")
        for s in shas:
            if not git_ok("merge-base", "--is-ancestor", s, "HEAD"):
                out.append(f"fix {s} is not a commit of this branch: {c[2]}")
            elif not git_ok("merge-base", "--is-ancestor", s, last):
                out.append(f"fix {s} of a {c[0]} came after the last review ({last}): have a reviewer read {last}..HEAD before GO, "
                           f"then update the Last review line: {c[2]}")
    return out
try:
    for c in dk_home.before_pr(root):
        if not any(plain(c) in plain(" ".join(row)) for row in commands):
            problems.append(f"home.yml requires `{c}` before a PR, but Commands run has no row for it: run it on HEAD and add the row, "
                            "or write 'NOT RUN: <reason>' as its result (rule H1)")
except dk_home.HomeError as e:
    problems.append(f"{e}: fix it, or the commands it requires before a PR stay unknown (rule H1)")
if section("Commands run") is not None and not commands:
    problems.append("Commands run lists no check: run the check command and record its result")


def failing(result):
    if re.match(r"[\W_]*(fail|not run|skip|thất bại|lỗi|không chạy|chưa chạy|bỏ qua|that bai|loi\b|khong chay|chua chay|bo qua)",
                result, re.I):
        return True
    if re.search(r"\b(did|could|can)\s*(not|n't)\s+(be\s+)?run|\bnot executed|\b(0|no)\s+tests?\s+(ran|run|were run|executed)"
                 r"|không chạy được|khong chay duoc|\b[1-9]\d*\s+new\s+(fail|error|regression)", result, re.I):
        return True
    # Known failures excuse only as many failures as they number: "3 failed (2 known)" still has one new failure.
    known = sum(int(n) for n in re.findall(r"\b(\d+)\s+(?:known|baseline)\b", result, re.I))
    total = max((int(n) for n in re.findall(r"\b(\d+)\s+(?:failed|failing|failures?|errors?)\b", result, re.I)), default=0)
    return total > known or (not known and bool(re.search(r"\bexit(\s+code)?\s*[:=]?\s*[1-9]", result, re.I)))


failed = [c[0] for c in commands if len(c) > 1 and failing(c[1])]
report_rel = os.path.relpath(os.path.realpath(args[0]), os.path.realpath(root)).replace(os.sep, "/")
status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=root).stdout.splitlines()
dirty = [ln[3:] for ln in status if not ln[3:].startswith(".dev-kit/") and ln[3:] != report_rel]
if re.search(r"Tree:.*uncommitted", setup or "", re.I) and not dirty:
    dirty = ["(named on the Tree line)"]
criteria = re.search(r"^[ \t]*[-*]?[ \t]*\**Criteria:\**[ \t]*(.*)$", text, re.M)
if not criteria or not criteria.group(1).strip(" *`"):
    problems.append("missing 'Criteria:' line under Review: how the acceptance criteria of the card or spec stand (rule S1)")
elif re.match(r"\W*<", criteria.group(1)):
    problems.append(f"the Criteria line is still the template's: {criteria.group(1)[:80]}")
elif re.search(r"\bnot met\b(?!\W+(?:none|0)\b)", criteria.group(1), re.I) and not blockers:
    problems.append("Criteria says one is not met, but no certain blocker is open: the finding that shows it is a blocker (rule S1). "
                    "Fixed since → write the line again")
verdict = re.search(r"Verdict:\s*\**\s*(NO-GO|GO)", text)
verdict_line = re.search(r"Verdict:[^\n]*", text)
if not verdict:
    problems.append("missing 'Verdict: GO | NO-GO'")
elif "|" in verdict_line.group() or ("NO-GO" in verdict_line.group() and re.search(r"(?<!NO-)\bGO\b", verdict_line.group())):
    problems.append(f"the Verdict line still has the template's choices, pick one: {verdict_line.group()}")
elif blockers and verdict.group(1) != "NO-GO":
    problems.append("open certain blocker but verdict is GO")
elif failed and verdict.group(1) != "NO-GO":
    problems.append(f"a required check failed or did not run but verdict is GO: {', '.join(failed)}")
elif dirty and verdict.group(1) != "NO-GO":
    problems.append(f"uncommitted changes outside .dev-kit/ ({', '.join(dirty[:5])}): the checks did not run on HEAD, so the verdict "
                    "is NO-GO until they are committed and the checks run again")
elif broken_after and verdict.group(1) != "NO-GO":
    problems.append(f"Reproduction: the fix is wrong for a way the real thing may behave, but the verdict is GO: {'; '.join(broken_after)}")
elif not blockers and not failed and not dirty and not broken_after and verdict.group(1) == "NO-GO":
    problems.append("verdict NO-GO without an open certain blocker, a failing check or uncommitted changes")
if base and verdict and verdict.group(1) == "GO":
    problems += unread_fixes()



def unproven(entry):
    """Why this line of the baseline's base-branch section does not show that the base branch failed the test; None when it does."""
    if re.search(r"accepted by the user", entry, re.I):
        return None
    m = re.search(r"\bbase\s+`?([0-9a-f]{7,40})\b", entry)
    if not m:
        return "names neither 'base <short SHA>' nor 'accepted by the user'"
    log = next((f for f in (root / ".dev-kit").glob("base-test-*.log") if (s := f.stem.removeprefix("base-test-")) and
                (s.startswith(m.group(1)) or m.group(1).startswith(s))), None)
    if not log:
        now = subprocess.run(["git", "merge-base", base, "HEAD"], capture_output=True, text=True).stdout.strip() if base else ""
        # A log of an older base may be gone; the entry of this branch's own base was written from a run made just now.
        return f"has no .dev-kit/base-test-{m.group(1)}.log" if now.startswith(m.group(1)) else None
    name = re.split(r"\s+[—–]\s+", entry)[0]
    names = {plain(name), plain(re.split(r"\s[›>]\s", name)[-1])} - {""}
    passed = re.compile(r"\s*(✓|√|✔|ok\b|pass(ed)?\b|--- pass)|.*\bpassed\W*$", re.I)
    lines = [re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", ln) for ln in log.read_text(encoding="utf-8", errors="ignore").splitlines()]
    if any(n in plain(ln) for ln in lines if not passed.match(ln) for n in names):
        return None
    return f"does not fail in {log.name}, so the base branch passes it"


baseline = root / ".dev-kit" / "baseline.md"
listed = re.search(r"^## Also failing on the base branch[^\n]*\n(.*?)(?=^## |\Z)", baseline.read_text(encoding="utf-8"), re.S | re.M) if baseline.is_file() else None
for entry in re.findall(r"^[-*] +(.+)$", listed.group(1), re.M) if listed else []:
    if not re.match(r"none\b|<", entry, re.I) and (why := unproven(entry)):
        problems.append(f"baseline.md lists a test as failing on the base branch, but it {why}: remove it and ask the user (rule B1): {entry[:120]}")



def same_finding(a, b):
    """Is it one finding, also after its line number, its tier or part of its wording changed?"""
    (loc_a, text_a), (loc_b, text_b) = a, b
    if {(os.path.basename(f), ln) for f, ln in locs(loc_a) if ln} & {(os.path.basename(f), ln) for f, ln in locs(loc_b) if ln}:
        return True
    words_a, words_b = (set(re.findall(r"\w{3,}", t.lower())) for t in (text_a, text_b))
    return bool(words_a and words_b) and len(words_a & words_b) * 2 >= min(len(words_a), len(words_b))


def deleted_rows():
    """Findings of the last rejected version of this report, at the same HEAD, that are gone now. The list lives in the git directory, so it
    never shows in git status; a report that passes ends it, and a new commit starts a new one."""
    def git(*a):
        return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8").stdout.strip()
    head, folder = git("rev-parse", "--verify", "-q", "HEAD"), git("rev-parse", "--git-path", "dev-kit-rejected")
    if not head or not folder:
        return []
    memory = pathlib.Path(folder) / (re.sub(r"[^\w.-]+", "_", report_rel) + ".json")
    try:
        old = json.loads(memory.read_text(encoding="utf-8"))
        before = [tuple(x) for x in old["findings"]] if old["head"] == head else []
    except (OSError, ValueError, KeyError, TypeError):
        before = []
    now = [(c, (c[2], c[3])) for c in certain + suspect if len(c) > 3]
    gone = [x for x in before if not any(same_finding(x, y) for _, y in now)]
    try:
        if problems or gone:
            memory.parent.mkdir(parents=True, exist_ok=True)
            memory.write_text(json.dumps({"head": head, "findings": gone + [y for c, y in now if c not in may_drop]}), encoding="utf-8")
        else:
            memory.unlink(missing_ok=True)
    except OSError:
        pass  # a read-only checkout: the other checks still count
    return gone


problems += [f"this finding was in the report when it was last rejected and is gone now: put it back (fixed: Status 'fixed <short SHA>'; no rule: "
             f"suspect, confidence 50–79; wrong: Status 'pushed back'): {loc} | {finding}" for loc, finding in deleted_rows()]

for p in problems:
    print("FAIL:", p)
print("OK" if not problems else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
