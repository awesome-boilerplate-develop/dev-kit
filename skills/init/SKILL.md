---
name: init
description: Set up dev-kit for this repo (commands, base branch, graph indexes, test baseline, standards, kanban board); add baseline, standards, index, ticket or constraints to redo one part, or home to set up a folder that holds several repos.
disable-model-invocation: true
---

# init

Scans the repo and sets up `.dev-kit/` for it: commands and base branch, graph indexes, a test baseline, standards for what the agent cannot learn from the code, and the kanban board if there is one.

## Before you start

**Harness.** Written for Claude Code, which replaces the plugin-root variable below with the dev-kit folder. If you see `${CLAUDE_PLUGIN_ROOT}` literally, your harness did not replace it: the dev-kit folder is two levels above this SKILL.md after resolving symlinks (the folder that contains `rules/RULES.md`). Read every `${CLAUDE_PLUGIN_ROOT}/…` below as a path in that folder, and first read `harness/<your harness>.md` there (`codex`, `copilot`, `opencode`, `antigravity`, `omp`): it maps `dk:<skill>`, subagents and the review agents to your tools.

Prepare, never run controller logic. Re-running only checks and fills gaps; never overwrite existing files. dev-kit is personal (rule O1): nothing it creates is committed, and it never edits a tracked file, so `git status --porcelain` ends as step 2 recorded it.

**Parts of a run.** `dk:init` runs steps 1–8. `dk:init index` runs step 4 (for example in a new worktree), `dk:init baseline` step 5 (the known-failure list may only shrink), `dk:init standards` step 6; `dk:init standards <a rule in words>` adds that one item (drafted and confirmed as in step 6). `dk:init ticket` runs step 7, to connect or change the board. In a git worktree, write config and standards to the main checkout's `.dev-kit/`: those are the ones read. `dk:init constraints` writes `.dev-kit/CONSTRAINTS.md` with part `constraint-driven-development` (`${CLAUDE_PLUGIN_ROOT}/parts/`), keeping its interview; skip it when the project has its own `CONSTRAINTS.md`.

**A home for several repos.** `dk:init home` runs none of the steps below: read `${CLAUDE_PLUGIN_ROOT}/skills/init/references/home.md` in full and follow it. Started without `home` in a folder that is no git repo but has several below it: say that `dk:init home` sets up such a folder, ask which one they mean, and with no one to answer stop there.

**One repo of a home.** Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/home.py show` (run it, do not read it). `no home` → skip, unless the folder above the repo root, or the one above that (`<home>/repos/<repo>`), has a `home.yml` with `version:` and `repos:`: then offer in the question of step 3 to link this repo to it. `dk:init ticket` started in the home is for the home itself: step 7 with its `.dev-kit/config.yml`, no repo needed. Otherwise, in a home, set up the repo the user names (none named: ask which of its `not set up` or `new:` repos; "all" → part 7 of `home.md`), run every command in that repo's folder, and read `${CLAUDE_PLUGIN_ROOT}/skills/init/references/home-repo.md`: it links the repo and the home both ways, in step 3 and after step 8, and replaces step 7. Rules `list_standards.py` lists as `team` come from the home: name them in step 6 and do not ask for them again.

## How to ask

Find out from the code, the graph and the files first; never ask what they answer. Ask only the questions the steps name, **one per message**, and wait for the answer. Never ask permission to run a step. Each question is a reply the user can read (not only reasoning or a tool log):

```text
Question 1 — commands and base branch

Found in package.json: test `npm run test-headless`, build `npm run build`; no lint script.
Base branch: origin/HEAD is `main` (last commit 14 months ago); the 20 newest merges go to `release-2` (yesterday).

A. (Recommended) base `release-2`, test `npm run test-headless`, build `npm run build`, no lint
B. The same commands, base `main`
Other: type your own answer
```

- Number questions from 1. Evidence comes from commands you ran. `A` is the recommended answer spelled out in full; at most 4 real choices; "default" means `A`, "skip" is always valid. A choice that names item IDs says in a few words what each ID is.
- With a choice tool (your harness file names it), write the heading and evidence as a reply first, then call the tool with the same choices.
- **Nobody can answer** (headless run, or the tool comes back skipped or empty): take `A`, list it as an assumption in the report, and do not ask again.

## Steps

### 1. Graph tool (machine; skipped when already done)
- Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py check` (run it, do not read it). Only if Graphify is missing, **ask** whether to install it (no question when the repo has `.codegraph/` or `.code-review-graph/`: the user already chose a graph, so install it and say so; default yes; about 120 MB in `~/.dev-kit/tools/`, a graphify the user already has is not touched): `graph.py install`. On no, note "rule G1 off: Graphify not installed" and skip step 4.
- Never run `graphify` itself: its `install` and `hook` commands register skills, hooks and instruction files.

### 2. Probe (no questions)
- Record `git status --porcelain`.
- Detect the test/lint/build commands, run with the package manager the repo declares (`packageManager` in `package.json`, else its lock file: `bun.lock`/`bun.lockb` bun, `pnpm-lock.yaml` pnpm, `yarn.lock` yarn, `package-lock.json` npm), the stack, the linters and type checkers with their configs, files already tracked under `.dev-kit/`, and the project's own `GLOSSARY.md`, `docs/adr/`, `CONSTRAINTS.md`.
- **Base branch:** `origin/HEAD` alone is not enough. Compare it with the branch the newest merge commits go into (across `refs/remotes`) and the current branch's upstream, with each one's last commit date and how far ahead it is. If they disagree, step 3 offers them as choices with that evidence.

- **Runtime version:** compare the one the repo names (`.nvmrc`, `.node-version`, `.tool-versions`, `engines`, `global.json`, its `Dockerfile` or CI) with what a new shell here gives (`node -v`, `python3 --version`, …). Not one it accepts → look for an installed one that is (`~/.nvm/versions/node/`, or what the version manager lists).

### 3. Commands and base branch (question)
- Show what you detected; the user confirms or corrects.
- **Each command in `config.yml` works as it stands in a new shell**, because the controllers run it so and no session remembers an `nvm use`. Where step 2 found the wrong runtime, the switch is part of every command, such as `PATH=$HOME/.nvm/versions/node/v20.19.5/bin:$PATH npm test`; a version in a comment or a report changes nothing. Try it with the version command in place of the tests (`PATH=… node -v`). Show both versions in the question. No fitting version installed → say so there, and offer the install command; never install a runtime unasked.
- Create `.dev-kit/` with `specs/`, `plans/`, `reports/` and a `.gitignore` containing `*`; write `.dev-kit/config.yml` from `${CLAUDE_PLUGIN_ROOT}/templates/config.yml`, with `kit_version` set to the `version` in `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json` (a re-run sets it again).
- **`config.yml` already there** (an earlier run, or written by the user): edit it in place. Keep every key, value and comment it has, including keys the template lacks (such as `ticket.profile`); add only the template's missing keys, not its header comment, and set `kit_version`. In the question, the commands already in the file are `A`; a detected command that differs is another choice. One that gets the wrong runtime in a new shell is the exception: `A` is the same command with the switch.

### 4. Code graph (question, default yes)
- In the question, say that it is built on this machine without an LLM, and give the expected size: count tracked source files (`.ts`, `.py`, `.cs`, `.go`, `.java`, …), about 0.02 MB each, in `.dev-kit/graph/`, which git already ignores.
- On yes: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py build`; on `graph: ready`, set `graph.graphify: true` in `config.yml`.
- **From dev-kit 1.18 or older:** `graph.codegraph` and `graph.crg` in `config.yml` are no longer read: remove both keys. `.codegraph/` and `.code-review-graph/` show the user already chose a graph: build without the question above. After `graph: ready`, delete both folders without asking and name them with their size in the report; they are generated indexes that nothing reads any more. Keep them if the build failed or git tracks files in them (`git ls-files`), and say why.

### 5. Baseline
- **Large suite (question):** count tracked test files (names with `.test.`, `.spec.` or `_test.`, or under `__tests__/`, `test/`, `tests/`). At 500 or more, **ask**: `A` (Recommended) run the tests and build now, or `B` measure later. Fewer than 500, or `dk:init baseline` itself: run without asking. On `B`, run nothing and go to step 6.
- Packages not installed: run the install the lock file calls for (`npm ci`, `dotnet restore`, …), with the same runtime switch as the commands of step 3. Only its failure shows that it cannot be installed: a refused registry lookup such as `npm view` does not, because the package cache or another feed may have everything. Do this before the question on a large suite.
- Run the test and build commands once, into `.dev-kit/baseline-test.log` and `.dev-kit/baseline-build.log`; take counts and failing names from those files, never by running again.
- **Green:** set `baseline: green` in `config.yml` (the template starts at `not-measured`, so a run that stops halfway claims nothing). **Red:** report counts and main failing groups, then **ask**: `A` (Recommended) accept the failures as known → `.dev-kit/baseline.md` from `${CLAUDE_PLUGIN_ROOT}/templates/baseline.md` (date, commit, command, totals, failing test names exactly as printed) and `baseline: known-failures`, or `B` stop and fix first. Stopping does not fix a test and leaves the standards unwritten; once tests are fixed, `dk:init baseline` shrinks the list. Never fix or skip tests here.
- **Could not run** (restore, auth, missing service): first retry once with what the repo itself names (the runtime version in `.nvmrc`, a `Dockerfile` or CI), without editing a tracked file or a sign-in. Still failing: quote the error and **ask**. The controllers need the same command, so without it `dk:story-runner` cannot work test first and `dk:pre-pr-check` cannot say GO; say that in the question.
  - `A` (Recommended) fix it now: name what the user has to do (the sign-in command, the service to start) or ask where the team documents it; when they answer, run the baseline again. If it fails again, ask again with `B` as the recommended answer.
  - `B` continue without a baseline. When nobody can answer, take this one, not `A`.
  - `C` stop.
- **No baseline** (measure later, or continue without one): `baseline: not-measured` in `config.yml`, and the report says why and to run `dk:init baseline`. Controllers then treat every failure as new until it succeeds.

### 6. Standards
Read `${CLAUDE_PLUGIN_ROOT}/skills/init/references/standards.md` in full and follow it: probe, draft, one question for the user's own rules, one checklist read-back, write, check.

### 7. Kanban board (question, optional)
- **In a home:** the board is the home's; for a repo, follow "In place of step 7" of `home-repo.md`, not the lines below.
- **Already connected** (`ticket:` in `config.yml` has `provider` with `site`, or `org` and `project`): in a full run ask nothing and name the board in the report. In `dk:init ticket`, show the board and ask whether to keep it (`A`) or change it.
- **Otherwise ask** whether they use a kanban board for this repo: `A` no, or later; `B` yes. `dk:init ticket` itself means yes. On `A` write nothing; the report says `/dk:init ticket` connects one later, and that `dk:ticket` offers it when needed.
- On yes, read `${CLAUDE_PLUGIN_ROOT}/skills/ticket/references/connect.md` in full and follow it. A sign-in left for later does not stop the run: put its command in the report.

### 8. Report
- Write `.dev-kit/init-report.md`: found, created, missing, answers and assumptions, standards enabled, the board (connected as whom, sign-in pending, or none), graph commands and the scan's first line, commands run with output. End with the ways to add to the setup later: `dk:init standards <a rule in words>`, `dk:init constraints` and, without a board, `dk:init ticket`. Say that git ignores everything init created, so no change shows in `git status`.
- Compare `git status --porcelain` with step 2: fix anything new through the exclude file (never `.gitignore`), or report it. Say a line was added to the exclude file only if you ran the command that added it, and quote it.
