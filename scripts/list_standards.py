"""List the standards files a skill must read (rule T1), so none is missed by a hand-made glob.
Usage (from the repo root): python3 list_standards.py [<path> ...] [--diff <base>]
Sources, in priority order: project (.dev-kit/standards/**/*.md), team (every *.md under standards.team in .dev-kit/config.yml;
when that is empty and the repo has a home, the standards folder of its home.yml, see home.py),
kit (each id in standards.kit is <kit>/standards/<id>.md). With paths, or --diff <base> (files changed in <base>...HEAD plus
uncommitted ones), a file is kept only when its applies_to matches one of them; without either, every file is listed (planning,
before the files are known). In a git worktree the config and the
standards of the main checkout are used, not the worktree's copy. Prints one line per file to read: path, id, topic, source; then the items to skip
(standards.disable) and the ids in config that match no file, and a note when config.yml was written by an older dev-kit
(its kit_version missing or lower than this kit's .claude-plugin/plugin.json). Always exits 0."""
import os
import pathlib
import re
import subprocess
import sys

import home as dk_home

sys.stdout.reconfigure(encoding="utf-8")
KIT = pathlib.Path(__file__).resolve().parent.parent


def glob_re(g):
    """Gitignore-like glob to regex: ** spans folders, * and ? stay inside one folder."""
    out, i = "", 0
    while i < len(g):
        if g.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif g.startswith("**", i):
            out, i = out + ".*", i + 2
        elif g[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif g[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(g[i]), i + 1
    return re.compile(out + "$")


def config_value(text, key):
    """`key:` under `standards:` in config.yml: a string, an inline list `[a, b]`, or `- a` lines below it."""
    lines, inside, found, items = text.splitlines(), False, None, []
    for line in lines:
        bare = re.sub(r"\s+#.*$", "", line).rstrip()
        if not inside:
            inside = bare == "standards:"
            continue
        if bare and not line[:1].isspace():
            break
        if found is None:
            m = re.match(rf"^\s+{key}:\s*(.*)$", bare)
            if m:
                v = m.group(1)
                if v.startswith("["):
                    return [x.strip().strip("\"'") for x in v.strip("[]").split(",") if x.strip()]
                if v:
                    return v.strip("\"'")
                found = len(line) - len(line.lstrip())
            continue
        m = re.match(r"^(\s+)-\s*(.+)$", bare)
        if m and len(m.group(1)) >= found:
            items.append(m.group(2).strip().strip("\"'"))
        elif bare:
            break
    return items if found is not None else None


def stale_config(text):
    """A note when kit_version in config.yml is missing or older than this kit, else None."""
    kit = dk_home.kit_version()
    m = re.search(r"^kit_version:[ \t]*[\"']?([^\"'#\n]*?)[\"']?[ \t]*(?:#.*)?$", text, re.M)
    wrote = m.group(1).strip() if m else ""
    if not dk_home.older(wrote):
        return None
    if not wrote and not re.search(r"^(base_branch|commands|standards):", text, re.M):  # dk:ticket wrote only ticket:
        return "note: .dev-kit/config.yml has no dk:init settings (commands, base branch, standards). Run /dk:init to add them."
    by = f"dev-kit {wrote}" if wrote else "an older dev-kit (no kit_version)"
    return f"note: .dev-kit/config.yml was written by {by}; this is dev-kit {kit}. Run /dk:init to refresh it."


def front(path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    meta = dict(re.findall(r"^(\w+):[ \t]*(.*?)[ \t]*$", fm.group(1), re.M)) if fm else {}
    globs = re.findall(r"[\"']([^\"']+)[\"']", meta.get("applies_to", "")) or \
        [x.strip() for x in meta.get("applies_to", "").strip("[]").split(",") if x.strip()]
    return meta.get("id", ""), meta.get("topic", ""), globs


def git(*args, cwd):
    r = subprocess.run(["git", *args], capture_output=True, text=True, cwd=cwd)
    return r.stdout.splitlines() if r.returncode == 0 else []


def main(argv):
    root = pathlib.Path((git("rev-parse", "--show-toplevel", cwd=".") or ["."])[0])
    paths, base, i = [], None, 0
    while i < len(argv):
        if argv[i] == "--diff" and i + 1 < len(argv):
            base, i = argv[i + 1], i + 2
        else:
            paths.append(argv[i])
            i += 1
    if base:
        paths += git("diff", "--name-only", f"{base}...HEAD", cwd=root)
        paths += git("diff", "--name-only", "HEAD", cwd=root)
        paths += git("ls-files", "--others", "--exclude-standard", cwd=root)
    rel = sorted({os.path.relpath(os.path.abspath(p), root).replace(os.sep, "/") if os.path.isabs(p) or os.path.exists(p)
                  else p.replace(os.sep, "/") for p in paths})
    filtered = bool(argv)

    own = dk_home.settings_root(root) or root  # in a git worktree the main checkout: the worktree has an old copy
    cfg = own / ".dev-kit" / "config.yml"
    text = cfg.read_text(encoding="utf-8") if cfg.is_file() else ""
    kit_ids = config_value(text, "kit") or []
    team = config_value(text, "team") or ""
    disable = config_value(text, "disable") or []
    if isinstance(kit_ids, str):
        kit_ids = [kit_ids]
    if isinstance(disable, str):
        disable = [disable]

    sources = []  # (path, source)
    proj = own / ".dev-kit" / "standards"
    sources += [(p, "project") for p in sorted(proj.rglob("*.md"))] if proj.is_dir() else []
    team = team if isinstance(team, str) else ""
    team_dir = own / os.path.expanduser(team) if team else None
    home_note = None
    if not team:
        team_dir, home_note = dk_home.standards(root)
    if team_dir and team_dir.is_dir():
        sources += [(p, "team") for p in sorted(team_dir.rglob("*.md"))]
    missing = []
    for kid in kit_ids:
        p = KIT / "standards" / f"{kid}.md"
        (sources.append((p, "kit")) if p.is_file() else missing.append(f"standards.kit: {kid}"))

    seen, rows, skipped, hidden = {}, [], 0, []
    off_files = {d for d in disable if "#" not in d}
    for path, src in sources:
        sid, topic, globs = front(path)
        if not sid or sid in seen:
            if src == "team" and not team and seen.get(sid) == "project":
                hidden.append(sid)
            continue
        seen[sid] = src
        if sid in off_files:
            continue
        if filtered and not any(glob_re(g).match(f) for g in globs for f in rel):
            skipped += 1
            continue
        shown = path.as_posix() if src == "kit" or (src == "team" and not team) or own != root else os.path.relpath(path, root)
        rows.append(f"{shown}\t{sid}\t{topic}\t{src}")
    for d in disable:
        if d.split("#")[0] not in seen and not (KIT / "standards" / f"{d.split('#')[0]}.md").is_file():
            missing.append(f"standards.disable: {d}")
    if team and not (team_dir and team_dir.is_dir()):
        missing.append(f"standards.team: {team} (no such folder)")

    if not cfg.is_file() and not team_dir:
        print("# no .dev-kit/config.yml: project standards only")
    print("# read every file below in full; project > team > kit on conflict"
          + (f"; {skipped} more do not apply to the {len(rel)} file(s) given" if filtered else "; no files given, so all are listed"))
    print("\n".join(rows) if rows else "# none")
    for d in disable:
        if "#" in d:
            print(f"skip item: {d}")
    for m in missing:
        print(f"no file: {m} (name it in the report)")
    for sid in hidden:
        print(f"note: {sid} of the home is not used: this repo has its own {sid}.")
    if home_note:
        print(f"note: {home_note}")
    copy = root / ".dev-kit" / "config.yml"
    if own != root and copy.is_file() and copy.read_text(encoding="utf-8") != text:
        print(f"note: .dev-kit/config.yml of this worktree is an old copy: use {cfg.as_posix()} instead, also for the commands and the base branch.")
    note = stale_config(text) if text else None
    if note:
        print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
