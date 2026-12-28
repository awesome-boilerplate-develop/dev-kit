"""Record one Test first row of a dk:story-runner report, right after the commit of its behaviour.
Usage: python3 test_first.py <report.md> "<behaviour>" "<test>" "<red: the failed assertion, quoted>"
Run it in the repo (or worktree) you committed in: the commit cell is HEAD, so it only works while HEAD is that behaviour's commit.
Creates the report from templates/report.md when it does not exist. Fills the row whose Behaviour cell has the same text, else adds one.
Refuses (exit 1, file unchanged) when HEAD already has a row (unless red starts with "after:": one commit may add several late tests), the row is already filled, uncommitted changes to tracked files show
the behaviour is not committed yet, or an argument is empty. A "|" in an argument becomes "/", a line break a space."""
import pathlib
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")  # rows quote test names and messages in any language; Windows pipes are cp1252


def stop(message):
    print("NOT RECORDED:", message)
    sys.exit(1)


def git(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        stop(f"git {a[0]} failed: {r.stderr.strip()}")
    return r.stdout.strip()


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


if len(sys.argv) != 5:
    print(__doc__)
    sys.exit(2)
report = pathlib.Path(sys.argv[1])
behaviour, test, red = (re.sub(r"\s+", " ", a.replace("|", "/")).strip() for a in sys.argv[2:])
if not (behaviour and test and red):
    stop("behaviour, test and red must all have text")

sha = git("rev-parse", "--short=7", "HEAD")
dirty = [ln for ln in git("status", "--porcelain", "--untracked-files=no").splitlines() if ".dev-kit/" not in ln]
if dirty:
    stop(f"uncommitted changes ({', '.join(d.split()[-1] for d in dirty[:3])}): HEAD must be the commit with this behaviour's test "
         "and code. Commit them if you have not; if you have, add what belongs to it with git commit --amend and stash the rest")

if report.is_file():
    text = report.read_text(encoding="utf-8")
else:
    text = (pathlib.Path(__file__).resolve().parent.parent / "templates" / "report.md").read_text(encoding="utf-8")
    text = re.sub(r"^### Reproduction.*?(?=^##? )", "", text, flags=re.S | re.M)  # that section is for dk:bug-fixer only
lines = text.splitlines()
start = next((i for i, ln in enumerate(lines) if re.match(r"###? Test first", ln)), None)
if start is None:
    stop(f"{report} has no 'Test first' section: copy it from templates/report.md")
rule = next((i for i in range(start + 1, len(lines)) if re.match(r"\|\s*:?-", lines[i]) or lines[i].startswith("#")), None)
if rule is None or lines[rule].startswith("#"):
    stop(f"the 'Test first' section of {report} has no table: copy it from templates/report.md")
end = rule + 1
while end < len(lines) and lines[end].startswith("|"):
    end += 1

rows = [ln for ln in lines[rule + 1:end] if not cells(ln)[0].startswith("<")]  # drop the template's example row
row = f"| {behaviour} | {test} | {red} | {sha} |"
at = None
for i, ln in enumerate(rows):
    c = cells(ln)
    if not red.lower().startswith("after:") and any(s.startswith(sha) or sha.startswith(s) for s in re.findall(r"\b[0-9a-f]{7,40}\b", c[-1])):
        stop(f"commit {sha} already has a row ({c[0]}): one behaviour, one commit, recorded before the next one starts")
    if c[0].casefold() == behaviour.casefold():
        if len(c) > 3 and re.search(r"\b[0-9a-f]{7,40}\b", c[3]):
            stop(f"this behaviour is already recorded with commit {c[3]}")
        at = i
if at is None:
    rows.append(row)
else:
    rows[at] = row
lines[rule + 1:end] = rows
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"recorded {sha}: {behaviour}")
