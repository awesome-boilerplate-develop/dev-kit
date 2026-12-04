"""What the git history shows that the files do not: files that change together, and files that change
whenever a file is added to a folder (a route table, a registry, every language file).
Usage: python3 scripts/history_scan.py [max_commits]   # from the repo root; default 20000 commits, merges skipped"""
import collections
import pathlib
import re
import subprocess
import sys

MIN_COMMITS = 20  # below this, counts from history are noise
BULK = 25  # a commit touching more files says nothing about which files belong together
MIN_TIMES, MIN_SHARE, TOP = 3, 0.6, 15
LOCKS = {"package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml"}
ASSETS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".woff", ".woff2", ".ttf", ".eot", ".pdf", ".lock"}
TEST = re.compile(r"\.(spec|test)$|[._-]tests?$|^tests?[._-]|(?<=[a-z0-9])Tests?$")


def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=off", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def bare(path):
    """Name without its last extension and test marker: a file, its test and its template give the same value."""
    return TEST.sub("", pathlib.PurePosixPath(path).stem)


def is_test(path):
    return bool(TEST.search(pathlib.PurePosixPath(path).stem))


def main():
    limit = sys.argv[1] if len(sys.argv) > 1 else "20000"
    tracked = {p for p in git("ls-files").splitlines() if pathlib.PurePosixPath(p).suffix.lower() not in ASSETS and pathlib.PurePosixPath(p).name not in LOCKS}
    commits = []  # newest first: (date, [(status letter, path)])
    for block in git("log", "--no-merges", "--name-status", "--date=short", "--pretty=format:%x00%ad", "-n", limit).split("\0")[1:]:
        date, *rows = block.strip().splitlines()
        files = [(r[0], r.split("\t")[-1]) for r in rows if "\t" in r]
        commits.append((date, [(s, p) for s, p in files if p in tracked]))
    if len(commits) < MIN_COMMITS:
        print(f"History too short ({len(commits)} commits, {MIN_COMMITS} needed): no evidence from history.")
        return
    print(f"{len(commits)} commits, {commits[-1][0]} to {commits[0][0]}.")

    changed, together = collections.Counter(), collections.Counter()
    added_in, with_added = collections.Counter(), collections.Counter()
    for _, files in commits:
        if len(files) > BULK:
            continue
        files = [(s, p) for s, p in files if not is_test(p)]  # a test changes with whatever it tests
        paths = [p for _, p in files]
        for a in paths:
            changed[a] += 1
            together.update((a, b) for b in paths if bare(b) != bare(a))  # not a file with its own test or template
        for folder in {str(pathlib.PurePosixPath(p).parent) for s, p in files if s == "A"}:
            added_in[folder] += 1
            with_added.update((folder, p) for s, p in files if s != "A")

    def rows(pairs, totals):
        hits = [(n, totals[a], a, b) for (a, b), n in pairs.items() if n >= MIN_TIMES and n / totals[a] >= MIN_SHARE]
        return sorted(hits, key=lambda h: (-h[0], h[2], h[3]))[:TOP]

    print("\n## Changed together (commits of more than", BULK, "files left out; tests, lock files, images and a file with its own template left out)")
    seen = set()
    for n, _, a, b in rows(together, changed):
        if (b, a) not in seen:
            seen.add((a, b))
            print(f"- {a} and {b}: together in {n} commits (changed in {changed[a]} and {changed[b]})")
    print("\n## Changed when a file is added to a folder")
    for n, total, folder, b in rows(with_added, added_in):
        print(f"- files were added under {folder}/ in {total} commits; {b} changed in {n} of them")


if __name__ == "__main__":
    main()
