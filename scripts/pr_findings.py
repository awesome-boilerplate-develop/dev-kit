#!/usr/bin/env python3
"""Remember what tools reported on pull requests (a scanner, a review bot), so that what keeps coming back can become a rule.
Some of them delete their comment once it is fixed, so old pull requests no longer show it.
Usage, from inside the repo:
  python3 pr_findings.py add <pr number> <tool> <rule id> "<what it asks, in a few words>"
  python3 pr_findings.py repeated                 rules seen on 2 or more pull requests, not yet in a standard and not declined
  python3 pr_findings.py decline <rule id>        the user does not want a rule for it: never suggest it again
Keeps .dev-kit/pr-findings.md in the main checkout, also when run in a worktree. The same rule on the same pull request counts once.
Rules are compared without a prefix and without the tool, since both get written in several ways: typescript:S1 (SonarCloud) = S1 (sonarqubecloud[bot]).
`add` prints the line for `repeated` when this rule has reached it. It suggests only: a rule is written by dk:init, after the user agreed.
Exit codes: 0 done, 2 usage error."""
import datetime
import re
import sys

from graph import checkouts

REPEATED = 2  # pull requests: once may be chance, and dk:init uses the same number for the comments it reads itself
HEAD = """# What tools reported on pull requests

Written by `scripts/pr_findings.py`. A rule seen on several pull requests is suggested as a standard; nothing here is a rule yet.

| Date | PR | Tool | Rule | What it asks |
|---|---|---|---|---|
"""


def clean(text):
    """One table cell: no line breaks, no pipes."""
    return re.sub(r"\s+", " ", text).replace("|", "/").strip()


def rows(text):
    """[date, pr, tool, rule, what] of every row; a declined rule has '-' as its pull request."""
    cells = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in text.splitlines() if ln.startswith("|")]
    return [c for c in cells if len(c) == 5 and re.match(r"\d{4}-\d\d-\d\d$", c[0])]


def key(rule):
    """typescript:S7780 and s7780 are the same rule."""
    return rule.rsplit(":", 1)[-1].strip().lower() or rule.lower()


def in_a_standard(root, rule):
    """The rule id stands in a project standard: S12 must not match S1234."""
    word = re.compile(rf"(?<![\w-]){re.escape(key(rule))}(?![\w-])", re.I)
    return any(word.search(p.read_text(encoding="utf-8", errors="ignore")) for p in (root / ".dev-kit" / "standards").rglob("*.md"))


def repeated(root, found):
    """(tool, rule, pull requests, what) for each rule worth a suggestion, most frequent first."""
    seen, declined = {}, set()
    for _, pr, tool, rule, what in found:
        if pr == "-":
            declined.add(key(rule))
            continue
        entry = seen.setdefault(key(rule), [tool, rule, [], what])
        if pr not in entry[2]:
            entry[2].append(pr)
    out = [e for k, e in seen.items() if len(e[2]) >= REPEATED and k not in declined and not in_a_standard(root, e[1])]
    return sorted(out, key=lambda e: -len(e[2]))


def show(entries):
    for tool, rule, prs, what in entries:
        print(f"repeated: {tool} {rule} on {len(prs)} pull requests ({', '.join('#' + p for p in prs)}): {what}")


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    want = {"add": 5, "repeated": 1, "decline": 2}
    if not argv or len(argv) != want.get(argv[0]):
        print(__doc__, file=sys.stderr)
        return 2
    args = [clean(a) for a in argv[1:]]
    if argv[0] == "add":
        args[0] = args[0].lstrip("#!")
        if not args[0].isdigit():
            print(f"not a pull request number: {argv[1]}", file=sys.stderr)
            return 2
    if not all(args):
        print("empty value", file=sys.stderr)
        return 2
    here, main_checkout = checkouts()
    root = main_checkout or here
    if root is None:
        print("not inside a git repo", file=sys.stderr)
        return 2
    path = root / ".dev-kit" / "pr-findings.md"
    text = path.read_text(encoding="utf-8") if path.is_file() else HEAD
    found = rows(text)
    if argv[0] == "repeated":
        show(repeated(root, found)) if repeated(root, found) else print("nothing repeated")
        return 0
    pr, tool, rule, what = args if argv[0] == "add" else ["-", "-", *args, "declined by the user"]
    if any((r[1], key(r[3])) == (pr, key(rule)) for r in found):
        print("already noted")
    else:
        row = [datetime.date.today().isoformat(), pr, tool, rule, what]
        if not path.parent.is_dir():  # nothing dev-kit writes shows up in git (rule O1)
            path.parent.mkdir()
            (path.parent / ".gitignore").write_text("*\n", encoding="utf-8")
        path.write_text(text.rstrip("\n") + "\n| " + " | ".join(row) + " |\n", encoding="utf-8")
        found.append(row)
        print("noted")
    if pr != "-":
        show([e for e in repeated(root, found) if key(e[1]) == key(rule)])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
