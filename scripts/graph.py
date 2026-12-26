#!/usr/bin/env python3
"""The code graph of dev-kit (rule G1): Graphify, run locally, without an LLM.
Usage, from inside the repo:
  graph.py check | install       is the pinned Graphify there / install it (dk:init asks the user first)
  graph.py build                 build the graph of this checkout (.dev-kit/graph/)
  graph.py ready                 refresh it; in a git worktree, build it when the main checkout has one
  graph.py review --base <ref>   refresh, then: changed functions, which of them no test names, who calls them
  graph.py <query> ...           def callers callees chain importers outline affected query explain path god-nodes cycles
Every Graphify command goes through this script because Graphify, run directly:
- sends docs to an LLM when it finds an API key: only variables it needs to start are passed on, and `--code-only`;
- rewrites graphify skills and plugins it finds in the home folder: GRAPHIFY_NO_AUTO_REFRESH;
- writes graphify-out/ into the repo: GRAPHIFY_OUT points into .dev-kit/, which git ignores;
- drops the text cross-check of `callers` without a word when ripgrep is missing: git grep does it then.
The install is the kit's own (~/.dev-kit/tools/); a graphify the user has is neither used nor changed.
`ready` and `review` exit 0 even when they fail: a missing graph never stops the work. The first line says what happened."""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

VERSION = "0.9.133"
OUT = ".dev-kit/graph"
OLD_INDEXES = (".codegraph", ".code-review-graph")  # the graph tools of dev-kit up to 1.18: their folder means the user said yes
QUERIES = {"def", "callers", "callees", "chain", "importers", "outline", "affected", "query", "explain", "path", "god-nodes", "cycles"}
KEEP_ENV = {"PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "SYSTEMROOT", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "PATHEXT", "COMSPEC"}
MAX_LINES = 80    # a query on a common name prints hundreds of lines
MAX_LISTED = 25   # files, and functions, named in the review summary
WORKERS = "4"     # Graphify's default is one process per core
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|specs?|e2e)/|[._-](test|spec|e2e|cy)\.\w+$|(^|/)test_[^/]*$|_test\.\w+$|Tests?\.\w+$")
CONSTRUCTORS = {"constructor", "__init__"}  # tests name the class instead
NO_CODE = re.compile(r"^\s*($|[@/#*}\])])")  # blank, decorator, comment, closing bracket: not a change of the function above


def tools():
    return pathlib.Path(os.environ.get("DK_TOOLS_DIR") or pathlib.Path.home() / ".dev-kit" / "tools") / f"graphify-{VERSION}"


def binary():
    return next((p for p in (tools() / "bin" / "graphify", tools() / "bin" / "graphify.exe") if p.exists()), None)


def git(*args, cwd=None):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout if r.returncode in (0, 1) else ""


def checkouts(cwd=None):
    """(this checkout, the main checkout); the same folder twice outside a worktree, (None, None) outside a repo."""
    top = git("rev-parse", "--show-toplevel", cwd=cwd).strip()
    if not top:
        return None, None
    common = git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd).strip()
    main = pathlib.Path(common).parent if pathlib.Path(common).name == ".git" else pathlib.Path(top)
    return pathlib.Path(top), main


def wanted(cwd=None):
    """True when this checkout or the main one has a graph, or an index of the earlier graph tools."""
    return any((d / OUT / "graph.json").is_file() or any((d / o).is_dir() for o in OLD_INDEXES) for d in checkouts(cwd) if d)


def graphify(top, *args):
    env = {k: v for k, v in os.environ.items() if k.upper() in KEEP_ENV}
    env.update(GRAPHIFY_OUT=OUT, GRAPHIFY_NO_AUTO_REFRESH="1", GRAPHIFY_NO_TIPS="1", PYTHONUTF8="1")
    return subprocess.run([str(binary()), *args], cwd=top, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def build(top):
    """Build or refresh (Graphify re-reads only files that changed). Returns an error, or None."""
    if not binary():
        return "Graphify is not installed (dk:init installs it)"
    kit = top / ".dev-kit"
    kit.mkdir(exist_ok=True)
    if not (kit / ".gitignore").exists():
        (kit / ".gitignore").write_text("*\n", encoding="utf-8")
    r = graphify(top, "extract", ".", "--code-only", "--max-workers", WORKERS)
    if r.returncode or not (top / OUT / "graph.json").is_file():
        said = [x for x in (r.stdout + "\n" + r.stderr).splitlines() if x.strip() and not x.lstrip().startswith("warning: skill at")]
        return (said or [f"exit {r.returncode}"])[-1][:200]
    return None


def ready(top):
    """One line: "graph: ready (refreshed|built)", "graph: no code graph" or "graph: failed: <error>"."""
    if not wanted(top):
        return "graph: no code graph"
    how = "refreshed" if (top / OUT / "graph.json").is_file() else "built"
    error = build(top)
    return f"graph: failed: {error}" if error else f"graph: ready ({how})"


def install():
    d = tools()
    if shutil.which("uv"):
        cmd, env = ["uv", "tool", "install"], {"UV_TOOL_DIR": d / "venv", "UV_TOOL_BIN_DIR": d / "bin"}
    elif shutil.which("pipx"):
        cmd, env = ["pipx", "install"], {"PIPX_HOME": d / "venv", "PIPX_BIN_DIR": d / "bin"}
    else:
        sys.exit("need uv or pipx to install Graphify (e.g. 'brew install uv')")
    subprocess.run([*cmd, f"graphifyy=={VERSION}"], env={**os.environ, **{k: str(v) for k, v in env.items()}}, check=True)


def check():
    b = binary()
    print(f"graphify {VERSION}: {b}" if b else f"graphify {VERSION}: missing")
    return 0 if b else 1


def changed_lines(top, base):
    """{file: set of changed line numbers in the new version that hold code}. A deletion counts for the line before it."""
    out, file, line = {}, None, 0
    for row in git("diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", f"{base}...HEAD", cwd=top).splitlines():
        if row.startswith("+++ "):
            file = row[6:].rstrip("\t") if row.startswith("+++ b/") else None
        elif row.startswith("@@"):
            m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))?", row)
            line = int(m.group(1))
            if file and m.group(2) == "0":
                out.setdefault(file, set()).add(line)
        elif row.startswith("+") and file:
            if not NO_CODE.match(row[1:]):
                out.setdefault(file, set()).add(line)
            line += 1
    return out


def changed_functions(graph, changed):
    """[(file, line, class or "", name, node id)] of the functions and methods whose lines changed. Types and class fields are left out."""
    owner = {e["target"]: e["source"] for e in graph["links"] if e["relation"] == "method"}
    label = {n["id"]: n["label"] for n in graph["nodes"]}
    by_file = {}
    for n in graph["nodes"]:
        m = re.match(r"L(\d+)", n.get("source_location") or "")
        if m and n.get("_callable"):
            by_file.setdefault(n["source_file"], []).append((int(m.group(1)), n))
    found = {}
    for file, lines in sorted(changed.items()):
        nodes = sorted(by_file.get(file, []), key=lambda x: x[0])
        for at in sorted(lines):
            before = [x for x in nodes if x[0] <= at]
            if before and before[-1][1]["label"].endswith("()"):
                start, n = before[-1]
                found[n["id"]] = (file, start, label.get(owner.get(n["id"]), ""), n["label"][:-2].strip("."), n["id"])
    return list(found.values())


def names_in_files(top, words):
    """{word: files that contain it as a whole word}, from tracked files."""
    out = {w: set() for w in words}
    if words:
        rows = git("grep", "-I", "-o", "-w", "-F", "--full-name", *[a for w in sorted(words) for a in ("-e", w)], cwd=top)
        for row in rows.splitlines():
            file, _, word = row.rpartition(":")
            if word in out:
                out[word].add(file)
    return out


def review(top, base):
    if not wanted(top):
        return ["no code graph"]
    if not git("rev-parse", "--verify", "-q", f"{base}^{{commit}}", cwd=top).strip():
        return [f"graph review failed: unknown base '{base}'"]
    error = build(top)
    if error:
        return [f"graph review failed: {error}"]
    graph = json.loads((top / OUT / "graph.json").read_text(encoding="utf-8"))
    changed = {f: lines for f, lines in changed_lines(top, base).items() if not TEST_FILE.search(f)}
    functions = changed_functions(graph, changed)
    label = {n["id"]: n["label"] for n in graph["nodes"]}
    source = {n["id"]: n["source_file"] for n in graph["nodes"]}
    callers, children, importers = {}, {}, {}
    for e in graph["links"]:
        if e["relation"] in ("calls", "indirect_call"):
            callers.setdefault(e["target"], set()).add(e["source_file"])
        elif e["relation"] in ("inherits", "extends", "implements"):
            children.setdefault(label.get(e["target"], ""), set()).add(label.get(e["source"], ""))
        elif e["relation"] in ("imports", "imports_from"):
            importers.setdefault(source.get(e["target"]), set()).add(e["source_file"])
    family = {}  # class: itself and the classes below it, whose users call the inherited method
    for cls in {f[2] for f in functions if f[2]}:
        family[cls], todo = {cls}, [cls]
        while todo:
            new = children.get(todo.pop(), set()) - family[cls] - {""}
            family[cls] |= new
            todo += new
    files = names_in_files(top, {f[3] for f in functions} | {c for names in family.values() for c in names})
    untested, total, used = {}, {}, []
    for file, line, cls, name, node in functions:
        total[file] = total.get(file, 0) + 1
        # a method name alone (list, get) is in many files: a file that uses this one names its class too
        named = set().union(*(files[c] for c in family[cls])) if cls else None
        hits = named if cls and name in CONSTRUCTORS else files[name] & named if cls else files[name]
        hits = hits | callers.get(node, set())
        users = hits if cls else hits & (importers.get(file, set()) | callers.get(node, set()))
        if not any(TEST_FILE.search(f) for f in hits):
            untested.setdefault(file, []).append(f"{name}:{line}")
        used.append((len({f for f in users if f != file and not TEST_FILE.search(f)}), f"{file}:{line} {cls + '.' if cls else ''}{name}"))
    gaps = sum(map(len, untested.values()))
    out = [f"graph review: {len(functions)} changed functions in {len(total)} files, {gaps} not named by any test"]

    def listed(title, rows):
        if rows:
            out.append(title)
            out.extend(f"- {r}" for r in rows[:MAX_LISTED])
            if len(rows) > MAX_LISTED:
                out.append(f"- … {len(rows) - MAX_LISTED} more")
    listed("Not named by any test, name:line per file (a test that goes through a caller or the screen does not show here: check before you report a gap):",
           [f"{f} ({len(names)} of {total[f]}): {' '.join(names)}" for f, names in sorted(untested.items(), key=lambda x: -len(x[1]))])
    listed("Used in the most other files (files that name it and its class, or name it and import its file):",
           [f"{where}: {n}" for n, where in sorted(used, key=lambda x: -x[0])[:10] if n > 1])
    others = len(changed) - len(total)
    if others:
        out.append(f"{others} more changed files have no changed function in the graph (types, templates, styles, config, other languages)")
    return out


def query(top, args):
    if not (top / OUT / "graph.json").is_file():
        print("no code graph in this checkout: run graph.py ready first", file=sys.stderr)
        return 4
    r = graphify(top, *args)
    lines = r.stdout.splitlines()
    if args[0] == "callers" and len(args) > 1 and not shutil.which("rg"):
        name = re.split(r"[.:]", args[1])[-1]
        lines += ["lines that contain the name (git grep; ripgrep is not installed):", *git("grep", "-nIw", "-F", "-e", name, cwd=top).splitlines()]
    print("\n".join(line[:300] for line in lines[:MAX_LINES]))
    if len(lines) > MAX_LINES:
        print(f"… {len(lines) - MAX_LINES} more lines: narrow it (Class.method or FILE:NAME), or grep")
    # Graphify asks to run its own `install` when it sees an older skill of the user: not for the agent to do
    errors = [line for line in r.stderr.splitlines() if line.strip() and not line.lstrip().startswith("warning: skill at")]
    if errors:
        print("\n".join(errors[-5:])[:500], file=sys.stderr)
    return r.returncode


def main(args):
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = args[0] if args else ""
    if cmd == "check":
        return check()
    if cmd == "install":
        if not binary():
            install()
        return check()
    if cmd not in {"build", "ready", "review"} | QUERIES:
        sys.exit(__doc__)
    top, _ = checkouts()
    if not top:
        print("not in a git repo")
        return 0
    if cmd == "build":
        error = build(top)
        print(f"graph: failed: {error}" if error else "graph: ready (built)")
        return 1 if error else 0
    if cmd == "ready":
        print(ready(top))
        return 0
    if cmd == "review":
        if len(args) != 3 or args[1] != "--base":
            sys.exit("usage: graph.py review --base <ref>")
        print("\n".join(review(top, args[2])))
        return 0
    if not binary():
        print("Graphify is not installed (dk:init installs it)", file=sys.stderr)
        return 4
    return query(top, args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
