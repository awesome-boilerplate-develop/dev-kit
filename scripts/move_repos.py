"""Move git repos of a home into one folder, with their git worktrees still working.
Usage (in the home): python3 move_repos.py <folder> <repo> [<repo> ...] [--go]
Without --go it only prints what would happen. Each repo is a path from here (web, apps/api); it goes to <folder>/<its name>.
Moved are only folders that are git repos of their own. Refused: a repo tracked by the git of this folder (a submodule), one that
is itself a worktree, a target that exists, a symlink. One refusal and nothing is moved. Nothing is copied or deleted.
After the move it repairs the links between each repo and its worktrees, and compares `git status` and the worktree list with before.
It changes no file's text: home.yml, .gitignore, .ignore and documents that name the old path are the caller's to change.
Exits 0 when all is well, 1 when a repo is refused or differs after the move, 2 on wrong usage."""
import pathlib
import re
import subprocess
import sys

import home as dk_home

sys.stdout.reconfigure(encoding="utf-8")


def git(*args, cwd):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


def trees(repo):
    """The paths of the repo's other worktrees that exist."""
    main = repo.resolve()
    paths = re.findall(r"^worktree (.+)$", git("worktree", "list", "--porcelain", cwd=repo)[1], re.M)
    return [p for p in (pathlib.Path(x).resolve() for x in paths) if p != main and p.is_dir()]


def refusal(here, src, dst):
    if src.is_symlink():
        return "is a symlink"
    if not (src / ".git").exists():
        return "is no git repo"
    top, main = dk_home.checkouts(src)
    if top != src.resolve() or main != top:
        return f"is a worktree or submodule of {main}"
    if git("ls-files", "--", src.relative_to(here).as_posix(), cwd=here)[1].strip():
        return "is tracked by the git of this folder"
    if here == src or here not in src.parents:
        return "is not inside this folder"
    return f"{dst.relative_to(here).as_posix()} exists already" if dst.exists() else ""


def main(argv):
    go, names = "--go" in argv, [a for a in argv if a != "--go"]
    if len(names) < 2 or any(n.startswith("-") for n in names):
        print(__doc__)
        return 2
    here = pathlib.Path.cwd().resolve()
    folder = here / names[0]
    if folder.parent != here or (folder / ".git").exists() or folder.is_symlink():
        print(f"refused: {names[0]}: the folder must lie directly in {here} and be no repo")
        return 1
    plan = [(here / n.rstrip("/\\"), folder / pathlib.PurePath(n).name) for n in dict.fromkeys(names[1:])]
    no = [(src, why) for src, dst in plan if (why := refusal(here, src, dst))]
    if len({dst for _, dst in plan}) < len(plan):
        no.append((folder, "two repos would get the same path"))
    for src, why in no:
        print(f"refused: {src.name}: {why}")
    if no:
        print("nothing moved")
        return 1
    bad = 0
    for src, dst in plan:
        label = f"{src.relative_to(here).as_posix()} -> {dst.relative_to(here).as_posix()}"
        old, before = src.resolve(), git("status", "--porcelain", cwd=src)
        linked = trees(src)
        note = f"  ({len(linked)} worktree(s))" if linked else ""
        if not go:
            print(f"would move: {label}{note}")
            continue
        folder.mkdir(exist_ok=True)
        try:
            src.rename(dst)
        except OSError as e:
            print(f"failed: {label}: {e.strerror or e} (a program may have files open there); the repos after it were not moved")
            return 1
        now = [dst / t.relative_to(old) if t.is_relative_to(old) else t for t in linked]
        if now:
            git("worktree", "repair", *map(str, now), cwd=dst)
        broken = [str(t) for t in now if dk_home.checkouts(t) != (t.resolve(), dst.resolve())]
        if git("status", "--porcelain", cwd=dst) != before or broken or sorted(trees(dst)) != sorted(t.resolve() for t in now):
            bad = 1
            print(f"CHECK: {label}: git status or its worktrees differ from before{': ' + ', '.join(broken) if broken else ''}")
        else:
            print(f"moved: {label}{note}")
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
