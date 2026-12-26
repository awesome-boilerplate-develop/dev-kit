# Graph playbook (rule G1)

The code graph is built by Graphify, on this machine and without an LLM. Every command goes through one script; below, `graph` means `python3 <dev-kit root>/scripts/graph.py` (the dev-kit root is the folder that contains this `rules/` folder). Run it, do not read it.
Never call `graphify` directly, and never run its `install`, `hook` or `extract`: they write skills, hooks and instruction files, or send documents to an LLM.
`<base>` is `base_branch` from `.dev-kit/config.yml` (default `main`).

## §1 Freshness (once per session, before the first query)
`graph ready` refreshes the graph; in a git worktree, which starts without one, it builds it when the main checkout has one (10 s for 1,300 files). Run it again after you changed code and before you query that code.
- `graph: no code graph` → skip this playbook, use grep and file reads as usual.
- `graph: failed: …` → go on without the graph and quote the error where a step asks for it.

## How far to trust it
Measured on 80 functions of a TypeScript repo: `callers` with its text check found 90% of the files that use a function, grep by name 100%; for a name that several classes share, 7 in 10 of the files it lists use another one.
- The graph is for finding your way. **Before you change, rename or delete an existing function, also `git grep -nw <name>`**: the graph misses calls through dependency injection, templates and tests.
- Read a hit before you count it as a caller.

## §2 Locate code
- Where something is defined: `graph def <name>` · the symbols of a file: `graph outline <file>`
- A question or an area: `graph query "<symbols or question>" --budget 1500`
- Who calls it, what it calls: `graph callers <Class.method>` · `graph callees <Class.method>`. `callers` prints the calls in the graph, then "graph-miss" lines found as text: read both.
- An ambiguous name lists the candidates: use `Class.method` or `FILE:NAME`.
- Trace a symptom backwards (debugging): start at the failing function, follow `graph callers` up to where the bad value is produced; `graph chain <from> <to>` shows the shortest call path.

## §3 Blast radius before changing existing code
- One symbol: `graph affected <Class.method> --depth 2` (also subclasses and references), then `git grep -nw <name>`
- A file you will touch: `graph importers <file>`

## §4 Existing tests (where to add a test, what to run first)
The graph does not see calls inside `describe`/`it` blocks. Use text: `git grep -lw <name> -- '*test*' '*spec*'`, and for a method also the name of its class.
Run the tests found here first, then the full check command.

## §5 Refactor support
- Hubs that many parts depend on: `graph god-nodes --top 10` · circular imports: `graph cycles`
- Characterization targets: §4 on every public symbol you will move; untested ones get characterization tests first.
- Rename or delete: every line of `git grep -nw <old name>`, templates and config included, is an edit site to handle or to explain.

## §6 Large work (story/refactor through plans)
- Module map for placing new code: `graph god-nodes --top 15`, then `graph query "<area>" --budget 1500` and `graph importers <file>` for the files the plan touches.

## §7 Review (pre-pr-check, code-review, task reviewers)
- Once, in the main session: `graph review --base <base>` (it refreshes the graph itself). It lists the changed functions no test names, and those used in the most other files. Give the whole output to every reviewer; its first line goes into the report.
- Spec axis / test engineer: each function listed as not named by any test is a question, not a finding: look for a test that reaches it through a caller or the screen. Without one, it must be covered or explained.
- Standards axis: `git grep -nw <name>` on new functions, for code nothing calls (Speculative Generality).
- SDD task review: `graph review --base <task base SHA>`.
