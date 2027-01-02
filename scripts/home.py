"""The home of several repos: one folder with a home.yml that names the repos and what they share (standards, how they run together).
Usage: python3 home.py show | repo [<name>] | check | scan
  show          the home and one line per repo, with the state of its own .dev-kit/ (read now, never copied into home.yml),
                and `new:` for a git repo below it that home.yml does not have
  repo [<name>] one repo with absolute paths; without a name, the repo of the current directory, also from a git worktree
  check         problems in home.yml and in the links between the home and its repos
  scan          the git repos below this folder, also before it has a home.yml, those of home.yml not on this machine, and the folder
                where a new repo goes
"Below" is directly in the folder or one folder further down (repos/web), never inside a repo.
The home is the nearest folder with a home.yml, from here up to the first git root; else the one `home:` in .dev-kit/config.yml
names (in a worktree, also that of the main checkout). A home.yml without top-level `version:` and `repos:` belongs to another tool.
Without a home every command prints "no home" and exits 0. Exits 1 on a home.yml that cannot be read or problems found, 2 on
wrong usage. Reads only: writes nothing, no network. The file format is in templates/home.yml, a small subset of YAML."""
import json
import os
import pathlib
import re
import subprocess
import sys

OLD_KEYS = ("graph.codegraph", "graph.crg")  # settings of dev-kit 1.18 and older that dk:init removes
TEXT_KEYS, LIST_KEYS = ("path", "clone", "owns", "run"), ("run_with", "before_pr")


class HomeError(Exception):
    """home.yml cannot be read; the message names the line."""


# ---------- home.yml ----------

def tokens(text):
    """(character, inside quotes) for each character; a quote opens only at the start of a value, so `don't` is plain text."""
    quote, start, i = "", True, 0
    while i < len(text):
        c = text[i]
        if quote:
            if (quote == '"' and c == "\\" or quote == c == "'" and text[i + 1:i + 2] == "'") and i + 1 < len(text):
                yield c, True
                yield text[i + 1], True
                i += 2
                continue
            yield c, True
            quote = "" if c == quote else quote
            start = False
        else:
            quote = c if start and c in "\"'" else ""
            yield c, bool(quote)
            start = c.isspace() or c in "[,"
        i += 1
    if quote:
        raise ValueError("a quote is not closed")


def without_comment(text):
    seen = " "
    for i, (c, quoted) in enumerate(tokens(text)):
        if c == "#" and not quoted and seen.isspace():
            return text[:i].rstrip()
        seen = c
    return text.rstrip()


def scalar(text):
    text = text.strip()
    if text[:1] in ("'", '"'):
        if len(text) < 2 or text[-1] != text[0]:
            raise ValueError("text after a closing quote")
        body = text[1:-1]
        return body.replace("''", "'") if text[0] == "'" else re.sub(r'\\(["\\])', r"\1", body)
    if text[:1] and text[0] in "{&*|>!%@`":
        raise ValueError(f"a value that starts with {text[0]} is not supported: put it in quotes")
    return text


def value(text):
    """A string, or a list for `[a, "b, c"]`."""
    text = text.strip()
    if not text.startswith("["):
        return scalar(text)
    if not text.endswith("]"):
        raise ValueError("a list must close with ] on the same line")
    items, item = [], ""
    for c, quoted in tokens(text[1:-1]):
        if c == "," and not quoted:
            items.append(item)
            item = ""
        elif c in "[]" and not quoted:
            raise ValueError("a list inside a list is not supported")
        else:
            item += c
    return [scalar(x) for x in [*items, item] if x.strip()]


def is_home(path):
    """Whether this home.yml is dev-kit's: other tools use the name too."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return False
    return all(re.search(rf"^{key}:", text, re.M) for key in ("version", "repos"))


def load(home):
    """{version, standards, repos: {name: {...}}, notes} of <home>/home.yml."""
    data, notes, section, repo, key, name_at, field_at = {"version": "", "standards": "", "repos": {}}, [], None, None, None, None, None
    try:
        lines = (home / "home.yml").read_text(encoding="utf-8-sig").splitlines()
    except UnicodeDecodeError:
        raise HomeError("home.yml is not UTF-8") from None
    except OSError as e:
        raise HomeError(f"home.yml cannot be read: {e.strerror}") from None
    for no, raw in enumerate(lines, 1):
        try:
            if section == "ticket" and raw[:1].isspace():
                continue  # ticket.py reads this section
            line = without_comment(raw)
            if not line.strip() or line == "---":
                continue
            indent = len(line) - len(line.lstrip())
            if "\t" in line[:indent]:
                raise ValueError("indent with spaces, not tabs")
            text = line.strip()
            if re.match(r"-(\s|$)", text):
                if section == "repos" and repo is not None and key in LIST_KEYS and field_at is not None and indent >= field_at:
                    repo.setdefault(key, []).append(scalar(text[1:]))
                    continue
                raise ValueError("a list item with no run_with: or before_pr: above it")
            m = re.match(r"(\"[^\"]*\"|'[^']*'|[^\s\"'\[{:][^:]*?)\s*:(?:\s+(.*))?$", text)
            if not m:
                raise ValueError("expected `key: value`")
            word, val = scalar(m.group(1)), value(m.group(2) or "")
            if indent == 0:
                section, repo, key = word, None, None
                if word in ("version", "standards"):
                    if isinstance(val, list):
                        raise ValueError(f"{word} is one value, not a list")
                    data[word] = val
                elif word == "repos":
                    if val:
                        raise ValueError("repos: takes one repo per line below it")
                elif word != "ticket":
                    notes.append(f"line {no}: unknown key {word}")
            elif section != "repos":
                if section in ("version", "standards", None):
                    raise ValueError("this line is indented under a key that has no parts")
            elif name_at is None or indent == name_at:
                if val:
                    raise ValueError(f"{word}: put its keys (path, owns, …) on the lines below it")
                if word in data["repos"]:
                    raise ValueError(f"the repo {word} is there twice")
                name_at, field_at, key = indent, None, None
                repo = data["repos"][word] = {}
            elif indent < name_at or (field_at is not None and indent != field_at):
                raise ValueError("the indentation does not match the lines above")
            else:
                field_at, key = indent, word
                if word not in TEXT_KEYS + LIST_KEYS:
                    notes.append(f"line {no}: unknown key {word}")
                elif word in repo:
                    raise ValueError(f"{word} is there twice")
                elif word in TEXT_KEYS and isinstance(val, list):
                    raise ValueError(f"{word} is one value, not a list")
                elif val:
                    repo[word] = [val] if word in LIST_KEYS and isinstance(val, str) else val
        except ValueError as e:
            raise HomeError(f"home.yml line {no}: {e}") from None
    return {**data, "notes": notes}


# ---------- versions ----------

def version(v):
    """'1.12.0' -> (1, 12, 0); anything else -> None."""
    parts = re.findall(r"\d+", v or "")
    return tuple(int(x) for x in parts[:3]) if re.fullmatch(r"\s*v?\d+(\.\d+){0,2}\s*", v or "") else None


def kit_version():
    """The version of this dev-kit, or ""."""
    try:
        file = pathlib.Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json"
        return json.loads(file.read_text(encoding="utf-8")).get("version", "")
    except (OSError, ValueError):
        return ""


def older(wrote):
    """Whether a config.yml with this kit_version ("" for none) was written by an older dev-kit than this one."""
    kit = version(kit_version())
    return kit is not None and (version(wrote) is None or version(wrote) < kit)


def keys(text):
    """The settings of a config.yml: `base_branch`, `commands.test`."""
    found, section = [], ""
    for line in text.splitlines():
        m = re.match(r"([ \t]*)([\w-]+):", line)
        if m and not m.group(1):
            section = m.group(2)
        if m:
            found.append(f"{section}.{m.group(2)}" if m.group(1) else section)
    return found


def lacking(text):
    """What dk:init would change in this config.yml of an older dev-kit: "lacks worktree", "still has graph.crg". Empty when only its
    version is old: every release raises that, and most leave the settings as they are."""
    if not older(setting(text, "kit_version")):
        return ""
    has = keys(text)
    want = keys((pathlib.Path(__file__).resolve().parent.parent / "templates" / "config.yml").read_text(encoding="utf-8"))
    missing, gone = [k for k in want if k not in has and k != "kit_version"], [k for k in OLD_KEYS if k in has]
    missing = [k for k in missing if k.split(".")[0] == k or k.split(".")[0] not in missing]  # a missing section, not each of its keys
    return "; ".join(([f"lacks {', '.join(missing)}"] if missing else []) + ([f"still has {', '.join(gone)}"] if gone else []))


# ---------- places ----------

def local_home(folder="."):
    """Whether this folder is a home whose git, if any, has no remote: its .dev-kit/ may then be committed."""
    return is_home(pathlib.Path(folder) / "home.yml") and not git("remote", cwd=folder)


def git(*args, cwd):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip() if r.returncode == 0 else ""


def checkouts(cwd="."):
    """(this checkout, the main one) of the git repo here; the same folder twice outside a worktree, None twice outside git."""
    top = git("rev-parse", "--show-toplevel", cwd=cwd)
    if not top:
        return None, None
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd)
    main = pathlib.Path(common).parent if pathlib.Path(common).name == ".git" else pathlib.Path(top)
    return pathlib.Path(top).resolve(), main.resolve()


def place(base, text):
    """A path from a file: ~ and absolute paths as they are, others from <base>."""
    return pathlib.Path(os.path.abspath(base / os.path.expanduser(text))).resolve()


def setting(text, key, under=None):
    """One plain value of .dev-kit/config.yml: a top-level key, or a key below <under>."""
    if under:
        m = re.search(rf"^{under}:[ \t]*(?:#.*)?\n((?:[ \t]+.*\n|[ \t]*\n|#.*\n)*)", text + "\n", re.M)
        text = m.group(1) if m else ""
    m = re.search(rf"^{'[ ]+' if under else ''}{key}:[ \t]*(.*)$", text, re.M)
    try:
        return scalar(without_comment(m.group(1))) if m else ""
    except ValueError:
        return ""


def config(root):
    path = root / ".dev-kit" / "config.yml"
    return path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""


def settings_root(cwd="."):
    """In a git worktree, the main checkout: its .dev-kit/ has the config and standards that count, the worktree only a copy from the day
    it was made. None when this checkout's own count: no worktree, no config.yml in the main one, or git tracks it (each branch its own)."""
    top, main = checkouts(cwd)
    if not top or top == main or not (main / ".dev-kit" / "config.yml").is_file() or git("ls-files", "--", ".dev-kit/config.yml", cwd=top):
        return None
    return main


def board(text):
    """The kanban board a ticket: section names, in a few words, or ""."""
    kind, where, project = (setting(text, k, "ticket") for k in ("provider", "org", "project"))
    where = where or setting(text, "site", "ticket")
    return f"{kind} {where}{f' / {project}' if project else ''}" if kind and where else ""


def find(cwd="."):
    """(home folder or None, a note when `home:` names a folder that is none)."""
    here = pathlib.Path(cwd).resolve()
    top, main = checkouts(here)
    for folder in (here, *here.parents):
        if is_home(folder / "home.yml"):
            return folder, None
        if folder == top:
            break
    for root in dict.fromkeys(r for r in (top, main) if r):
        named = setting(config(root), "home")
        if named:
            folder = place(root, named)
            if is_home(folder / "home.yml"):
                return folder, None
            return None, f"home: {named} in .dev-kit/config.yml has no dev-kit home.yml; going on without a home"
    return None, None


def standards(cwd="."):
    """(shared standards folder of the home or None, a note): the team layer of a repo that sets no standards.team."""
    home, note = find(cwd)
    if not home:
        return None, note
    try:
        named = load(home)["standards"]
    except HomeError as e:
        return None, f"{home}: {e}; its standards are not loaded"
    if not named:
        return None, None
    folder = place(home, named)
    return (folder, None) if folder.is_dir() else (None, f"standards: {named} in {home / 'home.yml'} is no folder")


def named_here(home, data, cwd="."):
    """The name in home.yml of the repo here (a worktree counts as its repo), or None."""
    here = checkouts(cwd)
    return next((n for n, r in data["repos"].items() if r.get("path") and place(home, r["path"]) in here), None)


def before_pr(cwd="."):
    """The commands home.yml requires before a PR of the repo here."""
    home, _ = find(cwd)
    if not home:
        return []
    data = load(home)
    return data["repos"].get(named_here(home, data, cwd), {}).get("before_pr", [])


def busy(path, base):
    """Why a new branch should not start in this checkout, or "" when it is free. In doubt it is busy."""
    changed = git("status", "--porcelain", "--untracked-files=no", cwd=path).splitlines()
    if changed:
        return f"{len(changed)} uncommitted file(s)"
    branch = git("branch", "--show-current", cwd=path)
    if not base:
        return "" if not branch else f"on {branch}, and the base branch is not known"
    if branch in ("", base):
        ahead = git("rev-list", "--count", f"origin/{base}..HEAD", cwd=path)
        return f"{ahead} commit(s) not in origin/{base}" if ahead not in ("", "0") else ""
    merged = subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", f"origin/{base}"], cwd=path, capture_output=True).returncode == 0
    return "" if merged else f"on {branch}, not merged into origin/{base}"


# ---------- commands ----------

def state(home, repo):
    """What a repo's own .dev-kit/ says now."""
    path = place(home, repo["path"]) if repo.get("path") else None
    if not path or not path.is_dir():
        return {"path": path, "there": False}
    text = config(path)
    linked = setting(text, "home")
    ready = bool(re.search(r"^(base_branch|commands|standards):", text, re.M))  # dk:ticket alone writes only ticket:
    return {"path": path, "there": True, "ready": ready, "kit": setting(text, "kit_version"), "text": text,
            "base": setting(text, "base_branch"), "baseline": setting(text, "baseline"),
            "link": "none" if not linked else "ok" if place(path, linked) == home else linked}


def folders(path):
    try:
        return sorted(d for d in path.iterdir() if d.is_dir())
    except OSError:
        return []


def below(top):
    """The git repos (and worktrees) directly in this folder or in a folder of it, such as repos/; never those inside a repo."""
    found = []
    for d in folders(top):
        if (d / ".git").exists():
            found.append(d)
        elif not d.name.startswith(".") and d.name != "node_modules" and not d.is_symlink():
            found += [x for x in folders(d) if (x / ".git").exists()]
    return found


def grouped(top, repo):
    """The folder that holds this repo and nothing but repos (repos/), else the repo: what an ignore line can name."""
    parent = repo.parent
    only = parent != top and all((x / ".git").exists() or x.name == ".DS_Store" for x in parent.iterdir())
    return parent if only else repo


def place_for_new(top, paths):
    """Where the next repo goes: the folder that has most repos of this home, else repos/."""
    inside = [p.parent for p in paths if p.parent == top or p.parent.parent == top]
    best = max(dict.fromkeys(inside), key=inside.count, default=top / "repos")
    return "./" if best == top else f"./{best.name}/"


def not_listed(home, data):
    """Paths, from the home, of the git repos below it that home.yml does not have; worktrees do not count."""
    known, new = {place(home, r["path"]) for r in data["repos"].values() if r.get("path")}, []
    for d in below(home):
        if d.resolve() not in known:
            path, main_checkout = checkouts(d)
            if path == main_checkout == d.resolve():
                new.append(d.relative_to(home).as_posix())
    return new


def cmd_show(home, data):
    print(f"home: {home}")
    shared = board(config(home)) or board((home / "home.yml").read_text(encoding="utf-8-sig", errors="replace"))
    print(f"board: {shared or 'none'}")
    for name, repo in data["repos"].items():
        s = state(home, repo)
        if not s["there"]:
            cells = ["not on this machine" + (f" (git clone {repo['clone']} \"{s['path']}\")" if repo.get("clone") and s["path"] else "")]
        else:
            cells = [f"branch {git('branch', '--show-current', cwd=s['path']) or '(detached or no git)'}"]
            cells += [f"dev-kit {s['kit'] or '(no version)'}" + (f", older than {kit_version()}: {lacking(s['text'])}" if lacking(s["text"]) else ""), f"base {s['base'] or '?'}", f"baseline {s['baseline'] or '?'}"] if s["ready"] \
                else ["not set up: run dk:init there"]
            cells.append({"none": "home not linked", "ok": "home ok"}.get(s["link"], f"home points to {s['link']}"))
            if board(s["text"]):
                cells.append(f"{'same board' if board(s['text']) == shared else 'own board'}: {board(s['text'])}")
        print("  ".join([name, str(s["path"] or "(no path)"), *cells]) + (f"  owns: {repo['owns']}" if repo.get("owns") else ""))
    if not data["repos"]:
        print("no repos in home.yml")
    for name in not_listed(home, data):
        print(f"new: {name}  not in home.yml: offer dk:init for the repo {name}")
    return 0


def cmd_repo(home, data, name):
    top, main = checkouts()
    if name is None:
        name = named_here(home, data)
        if name is None:
            print(f"this folder is no repo of {home / 'home.yml'}; its repos: {', '.join(data['repos']) or 'none'}")
            print("The user or the card names one of them: home.py repo <name>. Neither does, even if one looks obvious: ask the user "
                  "before any branch or edit; with no one to answer, stop there, change nothing and say which one you would take.")
            return 1
    if name not in data["repos"]:
        print(f"no repo {name} in {home / 'home.yml'}; its repos: {', '.join(data['repos']) or 'none'}")
        return 1
    repo = data["repos"][name]
    s = state(home, repo)
    out = [("repo", name), ("home", home), ("path", s["path"] or "(no path in home.yml)"), ("owns", repo.get("owns"))]
    if s["path"] and s["path"] == main and top != main:
        out.append(("this worktree", top))
    if not s["there"]:
        out += [("state", "not on this machine"), ("clone", repo.get("clone"))]
    else:
        out.append(("state", f"dev-kit {s['kit'] or '(no version)'}" if s["ready"] else "not set up: run dk:init there"))
        kit = s["path"] / ".dev-kit"
        out += [(key, setting(s["text"], key, "commands")) for key in ("check", "test", "lint", "build")]
        out += [("base_branch", s["base"]), ("baseline", s["baseline"])]
        why = busy(s["path"], s["base"])
        out += [("checkout", f"busy: {why}" if why else f"free (on {git('branch', '--show-current', cwd=s['path']) or 'no branch'})"),
                ("worktree rule", "always" if setting(s["text"], "worktree") == "always" else "auto")]
        trees = re.findall(r"^worktree (.+)\n(?:HEAD .*\n)?(?:branch refs/heads/(.+))?", git("worktree", "list", "--porcelain", cwd=s["path"]), re.M)
        out += [("worktree", f"{p}  on {b or 'no branch'}") for p, b in trees if pathlib.Path(p).resolve() != s["path"]]
        out += [("its own skills", s["path"] / d) for d in (".claude/skills", ".agents/skills") if (s["path"] / d).is_dir()]
        out += [(label, kit / rel) for label, rel in (("config", "config.yml"), ("known failures", "baseline.md"), ("standards", "standards"),
                                                      ("specs", "specs"), ("reports", "reports")) if (kit / rel).exists()]
    for other in repo.get("run_with", []):
        path = data["repos"].get(other, {}).get("path")
        out.append(("run_with", f"{other}  {place(home, path) if path else '(not in home.yml)'}"))
    out.append(("run", place(home, repo["run"]) if repo.get("run") else None))
    out += [("before_pr", c) for c in repo.get("before_pr", [])]
    print("\n".join(f"{k}: {v}" for k, v in out if v))
    return 0


def cmd_check(home, data):
    problems, notes, paths = [], list(data["notes"]), {}
    if data["version"] != "1":
        problems.append(f"version: {data['version'] or '(empty)'}: this dev-kit reads version 1")
    if data["standards"] and not place(home, data["standards"]).is_dir():
        problems.append(f"standards: {data['standards']} is no folder")
    if not data["repos"]:
        problems.append("repos: names no repo")
    for name, repo in data["repos"].items():
        s = state(home, repo)
        if not s["path"]:
            problems.append(f"{name}: no path")
        elif s["path"] in paths:
            problems.append(f"{name}: same path as {paths[s['path']]}")
        else:
            paths[s["path"]] = name
        for other in repo.get("run_with", []):
            if other == name or other not in data["repos"]:
                problems.append(f"{name}: run_with names {'itself' if other == name else other + ', which is no repo of this file'}")
        if repo.get("run") and not place(home, repo["run"]).is_file():
            problems.append(f"{name}: run: {repo['run']} is no file")
        if not repo.get("owns"):
            notes.append(f"{name}: no owns, so nothing says which work belongs there")
        if s["path"] and not s["there"]:
            notes.append(f"{name}: not on this machine: {s['path']}")
        elif s["there"]:
            if not s["ready"]:
                notes.append(f"{name}: not set up: run dk:init there")
            elif lacking(s["text"]):
                notes.append(f"{name}: set up by dev-kit {s['kit'] or '(no version)'}, older than {kit_version()}, {lacking(s['text'])}: dk:init home offers the update")
            if s["link"] not in ("ok", "none"):
                problems.append(f"{name}: home: in its .dev-kit/config.yml points to {s['link']}, not to {home}")
            elif s["link"] == "none" and s["ready"]:
                notes.append(f"{name}: no home: in its .dev-kit/config.yml, so work started there does not see this home")
    notes += [f"{name}: a git repo here that is not in home.yml: run dk:init for it" for name in not_listed(home, data)]
    for p in problems:
        print(f"problem: {p}")
    for n in notes:
        print(f"note: {n}")
    print(f"{'FAIL' if problems else 'OK'}: {home / 'home.yml'}, {len(data['repos'])} repo(s)")
    return 1 if problems else 0


def cmd_scan(here):
    """What dk:init home needs to know about this folder. A clone address is printed without the sign-in it may hold."""
    top, _ = checkouts(here)
    print(f"folder: {here}")
    print("git: " + ("none" if not top else "this folder is a repo" if top == here else f"inside the repo {top}"))
    known, repos, file = {}, {}, here / "home.yml"
    if is_home(file):
        repos = load(here)["repos"]
        known = {place(here, r["path"]): n for n, r in repos.items() if r.get("path")}
        print(f"home.yml: {len(known)} repo(s)")
    else:
        print("home.yml: " + ("belongs to another tool" if file.exists() else "none"))
    found = []
    for d in below(here):
        name = d.relative_to(here).as_posix()
        path, main_checkout = checkouts(d)
        if path != d.resolve():
            print(f"skipped: {name}  its .git cannot be read")
            continue
        if path != main_checkout:
            print(f"skipped: {name}  worktree of {main_checkout}")
            continue
        found.append(d)
        s = state(here, {"path": str(path)})
        cells = [f"repo: {name}", f"in home.yml as {known[path]}" if path in known else "not in home.yml",
                 f"dev-kit {s['kit'] or '(no version)'}" if s["ready"] else "not set up",
                 {"none": "home not linked", "ok": "home ok"}.get(s["link"], f"home points to {s['link']}")]
        if board(s["text"]):
            cells.append(f"board: {board(s['text'])}")
        if top:
            tracked = git("ls-files", "-s", "--", name, cwd=here)
            cells.append("submodule" if tracked.startswith("160000") else "git ignores it" if git("check-ignore", name, cwd=here)
                         else f"not ignored: /{grouped(here, d).relative_to(top).as_posix()}/")
        url = re.sub(r"^(\w+://)[^/@]*:[^/@]*@|^(https?://)[^/@]*@", lambda m: m.group(1) or m.group(2), git("remote", "get-url", "origin", cwd=path))
        print("  ".join(cells + ([f"clone: {url}"] if url else [])))
    for path, name in known.items():
        if not path.is_dir():
            url = repos[name].get("clone")
            print(f"missing: {name}  {path}  " + (f"clone: {url}" if url else "no clone: in home.yml"))
    if not found:
        print("no git repos below")
    print(f"new repos go in: {place_for_new(here, found + [p for p in known if p not in [f.resolve() for f in found]])}")
    return 0


def main(argv):
    sys.stdout.reconfigure(encoding="utf-8")
    if not argv or argv[0] not in ("show", "repo", "check", "scan") or len(argv) > (2 if argv[0] == "repo" else 1):
        print(__doc__, file=sys.stderr)
        return 2
    if argv[0] == "scan":
        here = pathlib.Path.cwd().resolve()
        try:
            return cmd_scan(here)
        except HomeError as e:
            print(f"error: {here}: {e}")
            return 1
    home, note = find()
    if not home:
        print("no home")
        if note:
            print(f"note: {note}")
        return 0
    try:
        data = load(home)
    except HomeError as e:
        print(f"error: {home}: {e}")
        return 1
    if argv[0] == "repo":
        return cmd_repo(home, data, argv[1] if len(argv) > 1 else None)
    return (cmd_show if argv[0] == "show" else cmd_check)(home, data)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
