---
name: code-refactor
description: Restructure code without changing behavior. Use when a tech-debt card asks to split or move modules.
---

# code-refactor

## Before you start

**Harness.** Written for Claude Code, which replaces the plugin-root variable below with the dev-kit folder. If you see `${CLAUDE_PLUGIN_ROOT}` literally, your harness did not replace it: the dev-kit folder is two levels above this SKILL.md after resolving symlinks (the folder that contains `rules/RULES.md`). Read every `${CLAUDE_PLUGIN_ROOT}/…` below as a path in that folder, and first read `harness/<your harness>.md` there (`codex`, `copilot`, `opencode`, `antigravity`, `omp`): it maps `dk:<skill>`, subagents and the review agents to your tools.

**Parts.** Steps name *parts*: playbooks at `${CLAUDE_PLUGIN_ROOT}/parts/<name>/SKILL.md` (absolute path). Read a part only when a step names it; relative paths inside a part resolve against that part's folder, so `../../rules/…` inside a part means `${CLAUDE_PLUGIN_ROOT}/rules/…`. Parts are not skills.

**Rules.** Apply the rules marked **on** in `${CLAUDE_PLUGIN_ROOT}/rules/RULES.md` (F1 flow ownership, F2 finish in this turn, C1 direct path, C2 review depth, B1 known failures, G1 graph tools, T1 standards, S1 severity scale, O1 output home, H1 home of several repos).

**Home (rule H1).** First run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/home.py repo` (run it, do not read it). `no home` → this repo stands on its own: skip this paragraph (a `note:` below it goes under the open questions). Anything else → Read `${CLAUDE_PLUGIN_ROOT}/rules/home.md` before you go on and follow it: which repo the card belongs to, the folder to work in, how several repos run together, what must pass before a PR. "Repo root" below then means that folder.

**Commands.** If `.dev-kit/config.yml` exists (written by `dk:init`), use its `commands.check` (else `commands.test`) and `base_branch` in place of `make check` and `main` below. A local base branch can be behind its remote, which puts other people's commits in the diff: when `git rev-list --count <base_branch>..$(git merge-base origin/<base_branch> HEAD)` prints more than 0, use `origin/<base_branch>` in place of `main` in every command below (no fetch needed). Without the file, or for a value it does not have (`dk:ticket` can write a `config.yml` with only a `ticket:` section), do not guess: use the base branch only when `git symbolic-ref --short refs/remotes/origin/HEAD` names it (else a local `main` that exists), and the check command only when the repo has it (a `check` target in the `Makefile`, a `test` script in `package.json`, or a test command its README gives). If either is missing, stop before changing anything and tell the user to run `/dk:init` first: a wrong base branch reviews the wrong diff, and a wrong command reports a check that never ran. If `.dev-kit/baseline.md` lists known failures, a check passes when no test fails outside that list; report new failures as blockers and newly passing tests separately. A test that fails outside that list, in any run of the check command from the first one on: do not run the suite or the test again to see whether it is unstable, not here and not on the base branch. Do what "A test fails outside the baseline" in step 1 of `${CLAUDE_PLUGIN_ROOT}/skills/pre-pr-check/SKILL.md` says (one run on the base branch, its log kept for the gate).

**Graph (rule G1).** Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py ready` once per session. `ready` → follow `${CLAUDE_PLUGIN_ROOT}/rules/graph-playbook.md` at the sections the steps name. `no code graph` → skip.

**Standards (rule T1).** From the repo root run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/list_standards.py` (run it, do not read it) and read in full every file it prints; do not list `.dev-kit/standards/` yourself (its files sit one folder down, by topic, so a glob or `ls` there shows only folders). It takes the project files under `.dev-kit/standards/`, the team folder `standards.team` and the kit ids `standards.kit` in `.dev-kit/config.yml`, leaves out `standards.disable`, and with paths, or `--diff <base>` for the files changed on the branch, keeps only files whose `applies_to` matches one of them: run it once before planning, and again with the files you will touch once you know them (reviewing a branch: `--diff` and `base_branch`). Skip the items it prints as `skip item:`. On conflict: project > team > kit. While planning apply `## Design`; while writing code apply `## Implement`. List the standards you applied in the report, and name each `no file:` line it prints under the standards (a renamed or removed id is not skipped silently) and each `note:` line under the open questions. It prints `# none` → skip.

**Branch.** Before the first commit, if HEAD is on `main` or detached, create a feature branch (`git switch -c <short-name>`) and commit there; never commit on `main`: `dk:pre-pr-check` reviews `main...HEAD`, which would then be empty, so the work would get no review and no verdict. Large work, and any work when `.dev-kit/config.yml` has `worktree: always`, gets its branch from part `using-git-worktrees`.

## Output

**Outputs** (rule O1). Everything this skill writes goes under `.dev-kit/`. Finish with `.dev-kit/reports/<short-name>.md` filled from `${CLAUDE_PLUGIN_ROOT}/templates/report.md`; keep it short, it is for a human reader. Severities use the dev-kit scale `blocker` / `major` / `minor` (rule S1). Run subagents in the foreground (Claude Code: `run_in_background: false` on every Agent call, its default is background) and wait for them in this turn; never schedule wakeups, loops or background waits (rule F2). End the final reply with: what was done, the verdict, and the report path.

## Steps

### 1. New interface
Decide the new interface (Read part `codebase-design` if the boundary is unclear).
- With G1: playbook §3 for what you will move (record the blast radius in the report); §5 hubs and circular imports if the target is not yet chosen.

### 2. Characterization tests
Characterization tests at the public interface first (G1: playbook §5 — every public symbol you move without tests gets one), pinning current behaviour for any input — including behaviour that looks wrong (record it in the report as a suspected bug; never fix it here).

### 3. Move in small steps
Rule C1 (G1: playbook §5, every line that names the old symbol is an edit site; check that nothing names it before deleting):
- move code in small steps here, check after each, commit each step;
- large work → the SDD parts as in story-runner.

### 4. Pre-PR check
Run skill `dk:pre-pr-check`; for large work, in the worktree before merging, as in story-runner step 4.
