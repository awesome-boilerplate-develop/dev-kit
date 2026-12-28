#!/usr/bin/env python3
"""The code graph of dev-kit (rule G1): Graphify, run locally, without an LLM.
Usage, from inside the repo:
  graph.py check | install       is the pinned Graphify there / install it (dk:init asks the user first)
  graph.py build                 build the graph of this checkout (.dev-kit/graph/)
  graph.py ready                 refresh it; in a git worktree, build it when the main checkout has one
  graph.py review --base <ref>   refresh, then: changed functions, which of them no test names, the files outside the diff that use them
  graph.py users <name>          every place that uses Class.method, FILE:name or name: git grep finds them, the graph sorts them;
                                 for an Angular directive, component or pipe also the templates that use its selector
  graph.py map                   the areas of the repo, what they use, its central parts and entry points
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
MAX_CHECK = 40    # files listed per group by `users`; the rest is counted, with the grep that shows it
MAX_USERS = 8     # files named per function in the review summary
AREAS = 20        # areas described in `map`: enough to tell the parts of a large repo apart, short enough to read before every plan
ENTRY = re.compile(r"(^|/)(main|server|cli|manage|worker|program|startup|__main__|wsgi|asgi)\.\w+$|^(src/)?(index|app)\.\w+$", re.I)
OWN = {"method", "contains", "declares", "case_of", "rationale_for"}  # links from a thing to its own parts: not a use
MAX_LISTED = 25   # files, and functions, named in the review summary
WORKERS = "4"     # Graphify's default is one process per core
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|specs?|e2e)/|[._-](test|spec|e2e|cy)\.\w+$|(^|/)test_[^/]*$|_test\.\w+$|Tests?\.\w+$")
CONSTRUCTORS = {"constructor", "__init__"}  # tests name the class instead
STYLES = (".css", ".scss", ".sass", ".less")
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
    # Without the shrink flag Graphify refuses to write a graph with fewer nodes, so it stays stale after code was removed.
    # An incomplete extraction is still refused.
    r = graphify(top, "extract", ".", "--code-only", "--allow-dedup-shrink", "--max-workers", WORKERS)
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


def names_in_files(top, words, *flags):
    """{word: {file: lines that contain it as a whole word}}, from tracked files."""
    out = {w: {} for w in words}
    if words:
        rows = git("grep", "-I", "-n", "-o", "-w", "-F", "--full-name", *flags, *[a for w in sorted(words) for a in ("-e", w)], cwd=top)
        for row in rows.splitlines():
            m = re.match(r"(.*?):(\d+):(.*)$", row)
            if m and m.group(3) in out:
                lines = out[m.group(3)].setdefault(m.group(1), [])
                if int(m.group(2)) not in lines:
                    lines.append(int(m.group(2)))
    return out


def line_of(node):
    m = re.match(r"L(\d+)", node.get("source_location") or "")
    return int(m.group(1)) if m else 0


def plain_name(node):
    return node["label"].removesuffix("()").strip(".")


class Graph:
    """graph.json, indexed by who uses what."""

    def __init__(self, top):
        self.top = top
        self.data = json.loads((top / OUT / "graph.json").read_text(encoding="utf-8"))
        self.nodes = {n["id"]: n for n in self.data["nodes"]}
        self.owner, self.callers, self.children, self.parents, self.importers = {}, {}, {}, {}, {}
        for e in self.data["links"]:
            source, target, how, file = e["source"], e["target"], e["relation"], e["source_file"]
            if how == "method":
                self.owner[target] = source
            elif how in ("calls", "indirect_call"):
                self.callers.setdefault(target, set()).add(file)
            elif how in ("inherits", "extends", "implements"):
                self.children.setdefault(self.label(target), set()).add(self.label(source))
                self.parents.setdefault(self.label(source), set()).add(self.label(target))
            elif how in ("imports", "imports_from"):
                self.importers.setdefault(self.file(target), set()).add(file)

    def label(self, id_):
        return self.nodes.get(id_, {}).get("label", "")

    def file(self, id_):
        return self.nodes.get(id_, {}).get("source_file", "")

    def family(self, cls):
        """The class, the classes below it (their users call the inherited method) and the bases above it (their users may get this one)."""
        found = {cls}
        for links in (self.children, self.parents):
            todo = [cls]
            while todo:
                new = links.get(todo.pop(), set()) - found - {""}
                found |= new
                todo += new
        return found

    def definitions(self, name):
        """[(file, line, class or "", node id)] of the functions, methods and classes with this name."""
        return sorted((n["source_file"], line_of(n), self.label(self.owner.get(i)), i) for i, n in self.nodes.items()
                      if n.get("_callable") and n.get("source_file") and plain_name(n) == name)

    def sort(self, hits, file, node, class_files):
        """{file: "confirmed" | "likely" | "check"} for the files with a hit, without the defining file. class_files: the files
        that name its class, None for a function outside a class."""
        name = plain_name(self.nodes[node]) if node in self.nodes else None
        callers = self.callers.get(node, set())
        close = self.importers.get(file, set()) if class_files is None else class_files
        namesakes = {}  # the lines that define the same name in an unrelated class are no use of this one; an override is
        family = self.family(self.label(self.owner.get(node))) - {""}
        for f, line, cls, i in self.definitions(name) if name else []:
            if i != node and cls not in family:
                namesakes.setdefault(f, set()).add(line)
        out = {}
        for f in (set(hits) | callers) - {file}:
            twin = file and f.rpartition(".")[0] == file.rpartition(".")[0]  # pay.component.html of pay.component.ts
            if f in callers:
                out[f] = "confirmed"
            else:
                used = not namesakes.get(f) or any(at not in namesakes[f] for at in hits[f])
                out[f] = "likely" if used and (f in close or twin) else "check"
        return out


def selectors(top, file, cls):
    """[(word, pattern of a use)] for the names a template uses instead of the class: the selector of an Angular directive or
    component, the name of a pipe. Neither grep for the class nor the graph finds those uses."""
    try:
        text = (top / file).read_text(encoding="utf-8", errors="replace")
    except (OSError, TypeError):
        return []
    at = re.search(rf"\bclass\s+{re.escape(cls)}\b", text) if cls else None
    decorators = list(re.finditer(r"@(Directive|Component|Pipe)\s*\(", text[:at.start()])) if at else []
    if not decorators or re.search(r"\bclass\s+\w+[^{;]*\{", text[decorators[-1].end():at.start()]):  # it belongs to a class above
        return []
    key = "name" if decorators[-1].group(1) == "Pipe" else "selector"
    value = re.search(rf"\b{key}\s*:\s*(['\"`])(.+?)\1", text[decorators[-1].end():at.start()], re.S)
    if not value:
        return []
    if key == "name":
        return [(value.group(2), re.compile(rf"\|\s*{re.escape(value.group(2))}(?![\w-])"))]
    out = {}
    for one in re.sub(r":not\([^)]*\)", "", value.group(2)).split(","):
        attributes = re.findall(r"\[\s*([\w-]+)", one)
        element = re.match(r"\s*([\w-]+)", one)
        for word in attributes:
            out[word] = re.compile(rf"(?<![\w-]){re.escape(word)}(?![\w-])")
        if element and not attributes:  # with an attribute the element is a plain tag, such as input[appX]
            out[element.group(1)] = re.compile(rf"<{re.escape(element.group(1))}(?![\w-])")
    return list(out.items())


def template_uses(top, file, cls):
    """{file: [(line number, text)]}: the uses of a class through its selector, outside its own file and style sheets."""
    out = {}
    for word, use in selectors(top, file, cls):
        for row in git("grep", "-I", "-n", "-F", "--untracked", "--full-name", "-e", word, cwd=top).splitlines():
            m = re.match(r"(.*?):(\d+):(.*)$", row)
            if m and m.group(1) != file and not m.group(1).endswith(STYLES) and use.search(m.group(3)):
                out.setdefault(m.group(1), []).append((int(m.group(2)), m.group(3).strip()[:120]))
    return out


def template_rows(top, file, cls):
    uses = template_uses(top, file, cls)
    if not uses:
        return []
    rows = [f"- {f}:{','.join(str(n) for n, _ in at[:8])}  {at[0][1]}" for f, at in sorted(uses.items())[:MAX_CHECK]]
    if len(uses) > MAX_CHECK:
        rows.append(f"- … {len(uses) - MAX_CHECK} more files")
    return ["", f"template (uses {cls} through {', '.join(w for w, _ in selectors(top, file, cls))}): {len(uses)}", *rows]


GROUPS = {"confirmed": "confirmed (a call in the graph)", "likely": "likely (the file also names its class or imports its file)",
          "check": "check (the same name as text: another class, a template, a test, a string, or a use the graph cannot see)"}


def users(top, target):
    """Every line that names the target, sorted by how sure it is that it means this one. grep decides what is listed, so nothing is lost."""
    file, colon, rest = target.rpartition(":")
    cls, _, name = (rest if colon else target).rpartition(".")
    found = names_in_files(top, {w for w in (name, cls) if w}, "--untracked")
    hits = found[name]
    if not hits:
        return [f"no line names {name}"]

    def rows(files, limit):
        out = []
        for f in sorted(files)[:limit]:
            lines = hits.get(f, [])
            try:
                said = (top / f).read_text(encoding="utf-8", errors="replace").splitlines()[lines[0] - 1].strip()[:120] if lines else ""
            except (OSError, IndexError):
                said = ""
            shown = ",".join(map(str, lines[:8])) + (f" (+{len(lines) - 8})" if len(lines) > 8 else "")
            out.append(f"- {f}:{shown}  {said}" if lines else f"- {f}  (under another name)")
        if len(files) > limit:
            out.append(f"- … {len(files) - limit} more files: git grep -nw {name}")
        return out
    if not (top / OUT / "graph.json").is_file():
        owner = cls or name
        home = file or next((f for f in git("grep", "-l", "-w", "--untracked", "--full-name", "-e", f"class {owner}", cwd=top).splitlines()), None)
        return [f"no code graph: text matches only, {len(hits)} files name {name}", *rows(hits, MAX_CHECK), *template_rows(top, home, owner)]
    graph = Graph(top)
    defs = [d for d in graph.definitions(name) if (not file or d[0] == file) and (not cls or d[2] == cls)]
    if len(defs) > 1 or (not defs and not cls and not file):
        head = [f"{name}: {len(defs)} definitions; ask again with Class.name or FILE:name to sort the matches"] if defs else [f"{name}: not a function or class in the graph (a field, a constant, a key?)"]
        return [*head, *[f"  {f}:{line} {c + '.' if c else ''}{name}" for f, line, c, _ in defs[:MAX_LISTED]], "",
                f"text matches: {len(hits)} files", *rows(hits, MAX_CHECK)]
    if defs:
        file, line, cls, node = defs[0]
    else:  # a field: the graph knows only its class
        owner = [d for d in graph.definitions(cls) if d[0] == file or not file] if cls else []
        file, line, node = (owner[0][0] if owner else file), 0, None
    class_files = set().union(*names_in_files(top, graph.family(cls), "--untracked").values()) if cls else None
    sure = graph.sort(hits, file, node, class_files)
    out = [f"users of {cls + '.' if cls else ''}{name} ({file}{f':{line}' if line else ''}): {len(sure)} other files"]
    if len(hits.get(file, [])) > 1:
        out.append(f"in its own file: lines {','.join(map(str, hits[file][:20]))}")
    for group, title in GROUPS.items():
        files = [f for f, g in sure.items() if g == group]
        if files:
            out += ["", f"{title}: {len(files)}", *rows(files, MAX_CHECK)]
    return out + template_rows(top, file, cls or name)


def review(top, base):
    if not wanted(top):
        return ["no code graph"]
    if not git("rev-parse", "--verify", "-q", f"{base}^{{commit}}", cwd=top).strip():
        return [f"graph review failed: unknown base '{base}'"]
    error = build(top)
    if error:
        return [f"graph review failed: {error}"]
    graph = Graph(top)
    in_diff = changed_lines(top, base)
    changed = {f: lines for f, lines in in_diff.items() if not TEST_FILE.search(f)}
    functions = changed_functions(graph.data, changed)
    family = {cls: graph.family(cls) for cls in {f[2] for f in functions if f[2]}}
    files = names_in_files(top, {f[3] for f in functions} | {c for names in family.values() for c in names})
    untested, total, used = {}, {}, []
    for file, line, cls, name, node in functions:
        total[file] = total.get(file, 0) + 1
        # a method name alone (list, get) is in many files: a file that uses this one names its class too
        named = set().union(*(files[c] for c in family[cls])) if cls else None
        if cls and name in CONSTRUCTORS:
            lines, tested = files[cls], named  # with injection every file that names the class would count: only those that create it do
            sure = {f: "confirmed" for f in graph.callers.get(node, set()) | graph.callers.get(graph.owner.get(node), set())}
        else:
            lines = files[name]
            sure = graph.sort(lines, file, node, named)
            tested = {f for f, group in sure.items() if group != "check"} if cls else set(sure)
        if not any(TEST_FILE.search(f) for f in tested):
            untested.setdefault(file, []).append(f"{name}:{line}")
        near = [f for f, group in sure.items() if group != "check" and f != file and not TEST_FILE.search(f)]
        outside = sorted((f for f in near if f not in in_diff), key=lambda f: (sure[f] != "confirmed", f))
        if outside:
            shown = ", ".join(f"{f}:{lines[f][0]} ({sure[f]})" if lines.get(f) else f"{f} ({sure[f]})" for f in outside[:MAX_USERS])
            more = [f"{len(outside) - MAX_USERS} more outside: graph.py users {cls + '.' if cls else ''}{name}"] if len(outside) > MAX_USERS else []
            more += [f"{len(near) - len(outside)} more in the diff"] if len(near) > len(outside) else []
            used.append((len(outside), "; ".join([f"{file}:{line} {cls + '.' if cls else ''}{name}: {shown}", *more])))
    templates = []
    for file, cls in sorted({(f[0], f[2]) for f in functions if f[2]}):
        outside = {f: at for f, at in template_uses(top, file, cls).items() if f not in in_diff and not TEST_FILE.search(f)}
        if outside:
            shown = ", ".join(f"{f}:{at[0][0]}" for f, at in sorted(outside.items())[:MAX_USERS])
            templates.append(f"{file} {cls}: {shown}" + (f"; {len(outside) - MAX_USERS} more: graph.py users {cls}" if len(outside) > MAX_USERS else ""))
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
    listed("Users the diff does not show: files outside it that use a changed function. Open each one and decide whether the new behaviour is right for it:",
           [row for _, row in sorted(used, key=lambda x: -x[0])])
    listed("Templates outside the diff that use a changed class through its selector. Open each one too:", templates)
    if functions:
        out.append("Not listed: readers of a field, constant or return value whose content the diff changes. For each one, run: "
                   f"python3 {pathlib.Path(__file__).resolve()} users <Class.field>")
    others = len(changed) - len(total)
    if others:
        out.append(f"{others} more changed files have no changed function in the graph (types, templates, styles, config, other languages)")
    return out


def repo_map(top):
    """Areas, central parts and entry points, from the graph; libraries and tests left out."""
    if not (top / OUT / "graph.json").is_file():
        return ["no code graph"]
    graph = Graph(top)
    files = {n["source_file"] for n in graph.nodes.values()
             if n.get("source_file") and n.get("file_type", "code") == "code" and not TEST_FILE.search(n["source_file"])}
    users_of, uses = {}, {}
    for e in graph.data["links"]:
        to, by = graph.file(e["target"]), e["source_file"]
        if e["relation"] in OWN or to == by or to not in files or by not in files or graph.nodes[e["target"]].get("file_type", "code") != "code":
            continue
        uses.setdefault(by, set()).add(to)
        if graph.nodes[e["target"]].get("_callable"):
            users_of.setdefault(graph.owner.get(e["target"], e["target"]), set()).add(by)  # a method counts for its class

    def under(folder):
        return [f for f in files if f.startswith(folder)]
    areas = {f.partition("/")[0] + "/" if "/" in f else "": 1 for f in files}
    areas = {a: len(under(a)) if a else sum("/" not in f for f in files) for a in areas}
    tried = set()
    while True:  # split the largest area while there is room, and one that holds much of the repo in any case
        big = max((a for a in areas if a and a not in tried), key=lambda a: areas[a], default=None)
        if big is None or areas[big] < 4 or (len(areas) >= AREAS / 2 and areas[big] < len(files) / 10):
            break
        tried.add(big)
        parts = {}
        for f in under(big):
            head, slash, _ = f[len(big):].partition("/")
            part = big + head + "/" if slash else big
            parts[part] = parts.get(part, 0) + 1
        del areas[big]
        areas.update(parts)

    def area(file):
        return max((a for a in areas if file.startswith(a) and (a or "/" not in file)), key=len, default="")
    ranked = sorted(users_of, key=lambda i: (-len(users_of[i]), i))
    symbols, needs = {}, {}
    for i in ranked:
        symbols.setdefault(area(graph.file(i)), []).append(plain_name(graph.nodes[i]))
    for by, tos in uses.items():
        for to in tos:
            if area(to) != area(by):
                needs.setdefault(area(by), {}).setdefault(area(to), set()).add(by)
    out = [f"repo map: {len(files)} code files (tests and libraries left out)", "",
           "Areas (files): most used parts → the areas it uses most"]
    by_size = sorted(areas.items(), key=lambda x: (-x[1], x[0]))
    for a, n in by_size[:AREAS]:
        most = sorted(needs.get(a, {}).items(), key=lambda x: (-len(x[1]), x[0]))[:3]
        out.append(f"- {a or './'} ({n}): {', '.join(symbols.get(a, [])[:4]) or '-'}" + (f" → {', '.join(t or './' for t, _ in most)}" if most else ""))
    if by_size[AREAS:]:
        out.append(f"- {len(by_size) - AREAS} smaller: " + ", ".join(a or "./" for a, _ in by_size[AREAS:AREAS * 3]))
    out += ["", "Central parts, with the number of other files that use them (a change here reaches far):"]
    out += [f"- {plain_name(graph.nodes[i])} ({graph.file(i)}:{line_of(graph.nodes[i])}): {len(users_of[i])}" for i in ranked[:15]]
    imported = set().union(*uses.values()) if uses else set()
    starts = sorted((f for f in uses if ENTRY.search(f) and f not in imported), key=lambda f: (f.count("/"), f))
    if starts:
        out += ["", "Entry points:", *[f"- {f}" for f in starts[:10]]]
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
    if cmd not in {"build", "ready", "review", "users", "map"} | QUERIES:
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
    if cmd == "users":
        if len(args) != 2:
            sys.exit("usage: graph.py users <Class.method | FILE:name | name>")
        print("\n".join(users(top, args[1])))
        return 0
    if cmd == "map":
        print("\n".join(repo_map(top)))
        return 0
    if not binary():
        print("Graphify is not installed (dk:init installs it)", file=sys.stderr)
        return 4
    return query(top, args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
