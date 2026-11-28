---
name: init
description: Sets up dev-kit for this machine and repo, including the standards checklist by topic. Use once before first using dev-kit controllers, to re-check the setup, or to re-run one part (index, baseline, standards). Not for working a card (use the dk controllers for that).
---

# init

Scans the repo and sets up `.dev-kit/` for it: commands and base branch, graph indexes, a test baseline, and the repo's standards, chosen in three stages (what the scan found in the code, what the kit suggests, what the user adds).

## Before you start

**Harness.** Written for Claude Code, which replaces the plugin-root variable below with the dev-kit folder. If you see `${CLAUDE_PLUGIN_ROOT}` literally, your harness did not replace it: the dev-kit folder is two levels above this SKILL.md after resolving symlinks (the folder that contains `rules/RULES.md`). Read every `${CLAUDE_PLUGIN_ROOT}/…` below as a path in that folder, and first read `harness/<your harness>.md` there (`codex`, `copilot`, `opencode`, `antigravity`, `omp`): it maps `dk:<skill>`, subagents and the review agents to your tools.

Prepare, never run controller logic. Re-running only checks and fills gaps; never overwrite existing files. dev-kit is personal (rule O1): nothing it creates is committed, and it never edits a tracked file, so `git status --porcelain` ends as step 2 recorded it.

## Steps at a glance

| Step | Asks | Writes |
|---|---|---|
| 1. Graph tools | only if a tool is missing | nothing in the repo |
| 2. Probe | nothing | nothing |
| 3. Commands and base branch | one question | `.dev-kit/`, `config.yml` |
| 4. Graph indexes | one question | the index folders, the repo's exclude file |
| 5. Baseline | only if red, or the tests could not run | `baseline-test.log`, `baseline-build.log`, `baseline.md` |
| 6. Standards | quick or detailed, then the three stages | `.dev-kit/standards/`, `config.yml` |
| 7. `CONSTRAINTS.md` | one question, detailed setup only | `.dev-kit/CONSTRAINTS.md` on yes |
| 8. Report | nothing | `init-report.md` |

**Parts of a run.** `dk:init` runs every step. `dk:init index` runs step 4 only (for example in a new worktree), `dk:init baseline` step 5 (the known-failure list may only shrink), `dk:init standards [found|kit|own]` step 6 (all three stages, or the one named).

## How to ask

Probe first: before each question, find out what you can from the code, the graph and the files, and never ask what the code already answers. Ask only the questions the steps name, in the order of the steps, **one question per message**, and wait for the answer before moving on. Never ask permission to run a step or to continue (the baseline runs without asking; after an answer, go straight to the next step).

**A question is one reply with these parts, in this order:**

1. a heading numbered from 1 in the order asked ("Question 1 — commands and base branch");
2. the evidence, from commands you ran, with everything the step asks you to show: a group's list in detail (every item: what it asks, why, where this repo hits it, with counts), the drafted items of a read-back, the explanation step 7 requires, the "how it fits this repo" part of a confirmation;
3. lettered choices, at most 4. `A` is the recommended answer, marked "(Recommended)" and spelled out in full, so the user sees exactly what it does. `B`, `C`, `D` are the real alternatives (another branch, "skip", "stop"); no filler choices;
4. a last line "Other: type your own answer" (a change, a value, item IDs, free text).

```text
Question 1 — commands and base branch

Found in package.json: test `npm run test-headless`, build `npm run build`; no lint script, no linter config.
Base branch: origin/HEAD is `main` (last commit 14 months ago). The 20 newest merge commits go to `release-2` (last commit yesterday, 412 commits ahead of `main`).

A. (Recommended) base `release-2`, test `npm run test-headless`, build `npm run build`, no lint
B. The same commands, base `main`
Other: type your own answer
```

**Answers.** "default" or Enter means `A`; "default" and "skip" are always valid answers. Never end a question with only "type default or a value".

**A choice that names item IDs explains them.** Write what each ID is in a few words, in the label or its description, for the IDs kept and for the IDs switched off: "Keep U2 (block a write while one is in flight); off: U1 error messages, U3 loading and error states, U4 reset after a write, U5 labels and keyboard", never "Keep U2, turn off U1/U3/U4/U5". The user must be able to choose from the choices alone.

**With a choice tool, the tool is only parts 3 and 4.** If your harness gives you a tool that asks the user with choices (your harness file names it), write parts 1 and 2 as a normal reply the user can read on screen, then call the tool with the same choices, `A` first with its "(Recommended)" label; add "Other" as a choice only if the tool does not offer free text itself. A choice label is a short summary of that reply, not a replacement for it. When the tool shows its question text, put the group's items there too, one per line (ID and a few words). Without such a tool, write the choices as text.

**Reasoning is not a reply.** Text that appears only in a thinking block or a tool log is not seen by the user. Parts 1 and 2 are written out for every question of a run, the last group as much as the first.

**Nobody can answer** (a headless run, or the tool comes back skipped or empty): take `A`, list it as an assumption in the report, and do not ask the same question again.

## Steps

### 1. Graph tools (machine; skipped when already done)

- Run `bash ${CLAUDE_PLUGIN_ROOT}/scripts/install-graph-tools.sh --check` (run the script, do not read it).
- Only if a tool is missing, **ask** whether to install it (default: yes).
  - Yes: run `bash ${CLAUDE_PLUGIN_ROOT}/scripts/install-graph-tools.sh --install` (pinned versions; tools already present are left alone) and use the absolute path it prints if the tool is not on PATH.
  - No: continue and note "rule G1 off: <tool> not installed".
- Never run `codegraph install` or `code-review-graph install`: they register MCP servers, hooks and instruction files.

### 2. Probe (no questions)

- Record `git status --porcelain`.
- Detect the test/lint/build commands (`Makefile`, `package.json`, `pyproject.toml`, …), the stack, the linters and type checkers with their configs (what they already enforce), files the repo already tracks under `.dev-kit/`, and the project's own `GLOSSARY.md`, `docs/adr/`, `CONSTRAINTS.md`.
- List the enabled plugins and remind the user to invoke `dk:<controller>` by name.
- **Base branch:** `origin/HEAD` alone is not enough (it can point at a branch nobody merges into any more). Compare it with the remote branch that recent pull requests merge into (the newest merge commits, such as "Merged PR …", across `refs/remotes`) and with the current branch's upstream; for each candidate note its last commit date and how many commits it is ahead of the others. If they agree, propose that branch; if not, step 3 asks it as a choice with that evidence.

### 3. Commands and base branch (question)

- Show what you detected; the user confirms or corrects.
- Create `.dev-kit/` with `specs/`, `plans/`, `reports/`, and `.dev-kit/.gitignore` containing `*` (git ignores the whole folder; do not touch the repo's `.gitignore`; `sdd/` comes later).
- Write `.dev-kit/config.yml` from `${CLAUDE_PLUGIN_ROOT}/templates/config.yml`.

### 4. Graph indexes (question, default: yes)

- **Size, in the question:** state the expected size from the number of code files the tools will index. Count source code only (`.ts`, `.js`, `.py`, `.cs`, `.go`, `.java`, … tracked by git), not templates, styles, assets or dependencies; about 0.16 MB per file for codegraph and 0.6 MB per file for code-review-graph (measured: 136 MB and 529 MB for ~850 indexed files, in a repo with ~1,450 files under `src/`).
- **On yes:** run `codegraph init` and `code-review-graph build`, and set `graph.codegraph` / `graph.crg` in `config.yml`.
- **Then fix `git status` in this step, not later:**
  - the repo's exclude file is `git rev-parse --path-format=absolute --git-path info/exclude` (in a worktree `.git` is a file, and the exclude file is shared by every worktree of the repo);
  - append to it each index folder that `git status --porcelain` now lists (codegraph keeps its own `.gitignore` visible, so `?? .codegraph/` appears and `.codegraph/` must be added), never `.dev-kit/` (its own `.gitignore` already hides it), and never a line that is already there;
  - check `git status --porcelain` is back to what step 2 recorded.
- Build the index before step 6: the standards probe uses it.

### 5. Baseline

- Run the test and build commands once, writing their output to `.dev-kit/baseline-test.log` and `.dev-kit/baseline-build.log` (never a shared folder such as `/tmp`); take counts, failing groups and failing test names from those files, never by running the suite again.
- **Green:** record it.
- **Red:** report the counts and main failing groups, then **ask**: stop (fix the baseline first) or accept the current failures as known. If accepted, write `.dev-kit/baseline.md` from `${CLAUDE_PLUGIN_ROOT}/templates/baseline.md`: date, commit, command, totals, and the failing test names, one per line, exactly as the runner prints them. Never fix or skip tests here.
- **Tests could not run** (restore, authentication, missing service or toolchain) is not a red baseline: report the error and **ask**: stop and fix the environment, or continue with the baseline marked "not measured" in `config.yml` and the report (controllers then treat every test failure as new until `dk:init baseline` succeeds).

### 6. Standards

- **Question first: quick or detailed setup**, in a full run and at the start of `dk:init standards`. A run of one named stage (`found`, `kit`, `own`) is detailed and skips this question.
  - `A` quick (Recommended): the agent probes and drafts every group as in detailed mode, takes each Recommended line itself, and asks once, with one read-back of everything it will write;
  - `B` detailed: one question per group, with the loop for the user's own conventions; a full run then asks step 7;
  - Other.
- Read in full and follow, from `${CLAUDE_PLUGIN_ROOT}/skills/init/references/`:
  - `standards-interview.md`, always: the probe, the three stages, the read-back;
  - `quick-setup.md`, in quick setup or a headless run: the ticked checklist and the tick forms;
  - `writing-standards.md`, before writing any standards file: IDs, where items go, `check_standards.py`.
- Everything written belongs to this repo: dev-kit is set up one repo at a time. Standards shared across repos (`standards.team`) are not offered yet; a path the user sets there by hand is still loaded by the controllers.

### 7. `CONSTRAINTS.md` (question, optional, default: no)

- Asked on its own after the standards are written, never folded into another question. In quick setup it is not asked (default no, said in the read-back).
- If the project has its own `CONSTRAINTS.md`, say that it will be read and skip the question.
- Otherwise Read `${CLAUDE_PLUGIN_ROOT}/skills/init/references/constraints-question.md` and ask it as written there.
- On yes: write `.dev-kit/CONSTRAINTS.md` via part `constraint-driven-development` (`${CLAUDE_PLUGIN_ROOT}/parts/`), keeping its one-question-at-a-time interview.

### 8. Report

- Write `.dev-kit/init-report.md`: found, created, missing, the answers and assumptions, the standards enabled, commands run with output.
- Compare `git status --porcelain` with step 2: it must be unchanged; fix anything new by adding it to the exclude file from step 4 (never `.gitignore`), or report it.
- Say a line was added to the exclude file only if you ran the command that added it in this run, and quote that command.
