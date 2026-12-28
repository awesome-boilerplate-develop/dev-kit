#!/usr/bin/env python3
"""Which tickets changed a file before, and what .dev-kit/ holds about them: the link from code to its documents.
Usage, from inside the repo: python3 scripts/history.py <file or folder>...
Prints per path: the ticket numbers in its commit messages (newest first, with date, commits and subject), below each one
its ticket, spec, plan and report in .dev-kit/; the documents that name the path; the newest commits without a number.
Read-only and local: no LLM, no network. It needs no code graph. Exit codes: 0 also when nothing is found, 2 usage error."""
import pathlib
import re
import sys

from graph import checkouts, git

MAX_COMMITS = 200  # per path: a hub file of a large repo has thousands, and the old ones no longer explain it
MAX_TICKETS = 12   # listed in full, newest first; the rest is one line of numbers
MAX_HASHES = 4     # commits named per ticket
MAX_DOCS = 5       # documents named per ticket, and per path
MAX_PLAIN = 3      # commits without a ticket number
DOCS = ("specs", "plans", "reports")
# "Merged PR 41234", "pull request #12", "(#12)" at the end of a squash commit: numbers of pull requests, not of tickets
PULL = re.compile(r"\b(?:merged\s+)?(?:pr|pull\s+request)\s*[#!]?\d+|\(#\d+\)\s*$", re.I | re.M)
TRAILER = re.compile(r"^(?:co-authored-by|signed-off-by|change-id|reviewed-by)\s*:.*$", re.I | re.M)
JIRA = re.compile(r"(?<![\w-])([A-Z][A-Z0-9]{1,9}-\d{1,6})(?![\w-])")
NOT_JIRA = re.compile(r"^(UTF|SHA|ISO|RFC|CVE|UTC|GMT|AES|MD|ES|HTTP|TLS|WCAG|IEEE|ANSI|CWE)-")
# A number is a ticket after "#", "AB#" or a word for one
MARKED = re.compile(r"(?<![\w&/])(?:AB)?#(\d{1,7})(?!\w)|\b(?:wi|work\s*items?|bug|story|task|issue|ticket|feature)[\s:(-]+(\d{4,7})(?![\w.])", re.I)
# Alone it is one only in the subject or at the start of a list item (the body also holds example values), and with 5-7
# digits, which leaves out years, ports and dates
ALONE = re.compile(r"(?<![\w.,:/#-])(\d{5,7})(?![\w.:/-]\w|\w)")
ITEM = re.compile(r"^\s*[-*]\s+(\d{5,7})(?![\w.])", re.M)


def tickets_in(message):
    """Ticket numbers in a commit message, in order, without doubles."""
    text = TRAILER.sub("", PULL.sub(" ", message))
    found = [k for k in JIRA.findall(text) if not NOT_JIRA.match(k)]
    subject, _, body = JIRA.sub(" ", text).partition("\n")
    found += [a or b for a, b in MARKED.findall(subject)] + ALONE.findall(subject)
    found += [a or b for a, b in MARKED.findall(body)] + ITEM.findall(body)
    return list(dict.fromkeys(found))


def commits(top, path):
    """[(hash, date, subject, tickets)] of the commits that changed the path, newest first; a file is followed through renames."""
    follow = [] if (top / path).is_dir() else ["--follow"]
    out = git("log", *follow, "--no-merges", f"-{MAX_COMMITS}", "--format=%h%x1f%as%x1f%s%x1f%B%x1e", "--", path, cwd=top)
    rows = [r.strip("\n").split("\x1f") for r in out.split("\x1e") if r.strip()]
    return [(h, day, subject, tickets_in(message)) for h, day, subject, message in rows]


class Documents:
    """The Markdown files of .dev-kit/, of this checkout and, in a git worktree, of the main one."""

    def __init__(self, roots, top):
        self.tickets, self.texts = {}, {}
        for root in dict.fromkeys(roots):
            kit = root / ".dev-kit"
            for f in sorted(kit.glob("tickets/**/ticket.md")):
                self.tickets.setdefault(f.parent.name, self.shown(f, top))
            for f in sorted(f for d in DOCS for f in (kit / d).glob("**/*.md") if not f.name.endswith(".pr-body.md")):
                try:
                    self.texts.setdefault(f.relative_to(kit), (self.shown(f, top), f.read_text(encoding="utf-8", errors="replace")))
                except OSError:
                    continue

    @staticmethod
    def shown(f, top):
        return f.relative_to(top).as_posix() if f.is_relative_to(top) else str(f)

    def naming(self, word):
        """Specs, plans and reports with this word in their name or text."""
        whole = re.compile(rf"(?<!\w){re.escape(word)}(?!\w)")
        in_text = re.compile(rf"#{word}(?!\w)") if word.isdigit() and len(word) < 5 else whole  # a bare 42 is in any report
        return [path for rel, (path, text) in self.texts.items() if whole.search(rel.stem) or in_text.search(text)]


def some(items, limit):
    return ", ".join(items[:limit]) + (f" (+{len(items) - limit})" if len(items) > limit else "")


def history(top, path, docs):
    log = commits(top, path)
    if not log:
        return [f"history of {path}: no commit changed it"]
    seen = {}
    for h, day, subject, numbers in log:
        for n in numbers:
            seen.setdefault(n, []).append((h, day, subject))
    plain = [c for c in log if not c[3]]
    out = [f"history of {path}: {len(seen)} tickets in {len(log) - len(plain)} commits; {len(plain)} commits name none"
           + (f" (newest {MAX_COMMITS} commits only)" if len(log) == MAX_COMMITS else "")]
    known = 0
    for n, rows in list(seen.items())[:MAX_TICKETS]:
        out.append(f"- {n} ({rows[0][1]}; {some([r[0] for r in rows], MAX_HASHES)}): {rows[0][2][:120]}")
        about = [docs.tickets[n]] if n in docs.tickets else []
        known += bool(about)
        about += docs.naming(n)
        if about:
            out.append(f"    {some(about, MAX_DOCS)}")
    if len(seen) > MAX_TICKETS:
        out.append(f"- older: {some(list(seen)[MAX_TICKETS:], MAX_TICKETS * 2)}")
    if seen and known < min(len(seen), MAX_TICKETS):
        out.append("A ticket without a ticket.md below it is not in .dev-kit/tickets; its commits show what it changed: git show <hash>")
    named = docs.naming(path) or docs.naming(pathlib.PurePosixPath(path).name)
    if named:
        out.append(f"Documents that name it: {some(named, MAX_DOCS)}")
    if plain:
        out.append("Newest commits without a ticket: " + "; ".join(f"{h} {day} {subject[:80]}" for h, day, subject, _ in plain[:MAX_PLAIN]))
    return out


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")
    if not args or args[0].startswith("-"):
        sys.exit(__doc__) if args[:1] in (["-h"], ["--help"]) else print(__doc__, file=sys.stderr)
        return 2
    top, main_checkout = checkouts()
    if not top:
        print("not in a git repo")
        return 0
    docs, out = Documents([top, main_checkout], top), []
    for arg in args:
        full = pathlib.Path(arg).resolve()
        if not full.is_relative_to(top.resolve()):
            out.append(f"history of {arg}: not in this repo")
            continue
        out += [*([""] if out else []), *history(top, full.relative_to(top.resolve()).as_posix(), docs)]
    if git("rev-parse", "--is-shallow-repository", cwd=top).strip() == "true":
        out.append("Shallow clone: older commits are missing here.")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
