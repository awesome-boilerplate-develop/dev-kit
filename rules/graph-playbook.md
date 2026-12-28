# Graph playbook (rule G1)

The code graph is built by Graphify, on this machine and without an LLM. Every command goes through one script; below, `graph` means `python3 <dev-kit root>/scripts/graph.py` (the dev-kit root is the folder that contains this `rules/` folder). Run it, do not read it.
Never call `graphify` directly, and never run its `install`, `hook` or `extract`: they write skills, hooks and instruction files, or send documents to an LLM.
`<base>` is `base_branch` from `.dev-kit/config.yml` (default `main`).

## §1 Freshness (once per session, before the first query)
`graph ready` refreshes the graph; in a git worktree, which starts without one, it builds it when the main checkout has one (10 s for 1,300 files). Run it again after you changed code and before you query that code.
- `graph: no code graph` → skip this playbook, use grep and file reads as usual.
- `graph: failed: …` → go on without the graph and quote the error where a step asks for it.

## How far to trust it
grep finds, the graph sorts. `graph users <name>` lists every line `git grep` finds, tracked or new, and sorts the files by what the graph knows. Measured on 80 functions of a TypeScript repo (real uses by the type checker): no file missed, and of the files listed as
- **confirmed** (a call in the graph) 58 of 58 use the function;
- **likely** (the file also names its class or a relative of it, or imports its file) 6 in 10;
- **check** (the same name as text) 3 in 100: other classes, but also templates, dependency injection and strings, which no graph sees;
- **template**: for an Angular directive, component or pipe, the files that use it through its selector or pipe name. They never name the class.

So open the confirmed, likely and template files; for `check`, read the printed line. **Before you rename or delete, no group may be skipped.**

## §2 Locate code
- A repo or area you do not know yet: `graph map` (areas with their main parts and what they depend on, central parts, entry points).
- Where something is defined: `graph def <name>` · the symbols of a file: `graph outline <file>` · words from the task: `git grep`
- Who uses it: `graph users <Class.method>` (also `FILE:name`, a class, or a field as `Class.field`; a name with several definitions lists them) · what it calls: `graph callees <Class.method>`
- Trace a symptom backwards (debugging): start at the failing function, follow `graph users` up to where the bad value is produced; `graph chain <from> <to>` shows the shortest call path.

## §3 Blast radius before changing existing code
- What you will change: `graph users <Class.method>`, and again for each public function above it whose result changes too. A field whose meaning or value changes: `graph users <Class.field>`.
- A file you will touch: `graph importers <file>`

## §4 Existing tests (where to add a test, what to run first)
The graph does not see calls inside `describe`/`it` blocks. Use text: `git grep -lw <name> -- '*test*' '*spec*'`, and for a method also the name of its class.
Run the tests found here first, then the full check command.

## §5 Refactor support
- Hubs that many parts depend on: `graph god-nodes --top 10` · circular imports: `graph cycles`
- Characterization targets: §4 on every public symbol you will move; untested ones get characterization tests first.
- Rename or delete: every line of `git grep -nw <old name>` (`graph users` shortens long lists), templates and config included, is an edit site to handle or to explain.

## §6 Large work (story/refactor through plans)
- Where new code belongs: `graph map`, then `graph outline <file>` and `graph importers <file>` for the files the plan touches, and `graph users` for each existing function it changes.

## §7 Review (pre-pr-check, code-review, task reviewers)
- Once, in the main session: `graph review --base <base>` (it refreshes the graph itself). It lists the changed functions no test names, and the files and templates **outside the diff** that use a changed function or its class. Give the whole output to every reviewer; its first line goes into the report.
- Every reviewer: the diff does not show those outside files, so open each one at the line given and decide whether the new behaviour is right for it. For a field or constant that now holds something else, which the list leaves out, run `graph users <Class.field>` and check its readers.
- Spec axis / test engineer: each function listed as not named by any test is a question, not a finding: look for a test that reaches it through a caller or the screen. Without one, it must be covered or explained.
- Standards axis: `git grep -nw <name>` on new functions, for code nothing calls (Speculative Generality).
- SDD task review: `graph review --base <task base SHA>`.
