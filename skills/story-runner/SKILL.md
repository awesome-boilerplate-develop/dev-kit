---
name: story-runner
description: Deliver a feature/story card. Use when a kanban story must be clarified, implemented with tests and checked.
---

# story-runner

## Before you start

**Harness.** Written for Claude Code, which replaces the plugin-root variable below with the dev-kit folder. If you see `${CLAUDE_PLUGIN_ROOT}` literally, your harness did not replace it: the dev-kit folder is two levels above this SKILL.md after resolving symlinks (the folder that contains `rules/RULES.md`). Read every `${CLAUDE_PLUGIN_ROOT}/…` below as a path in that folder, and first read `harness/<your harness>.md` there (`codex`, `copilot`, `opencode`, `antigravity`, `omp`): it maps `dk:<skill>`, subagents and the review agents to your tools.

**Parts.** Steps name *parts*: playbooks at `${CLAUDE_PLUGIN_ROOT}/parts/<name>/SKILL.md` (absolute path). Read a part only when a step names it; relative paths inside a part resolve against that part's folder, so `../../rules/…` inside a part means `${CLAUDE_PLUGIN_ROOT}/rules/…`. Parts are not skills.

**Rules.** Apply the rules marked **on** in `${CLAUDE_PLUGIN_ROOT}/rules/RULES.md` (F1 flow ownership, F2 finish in this turn, C1 direct path, C2 review depth, G1 graph tools, T1 standards, S1 severity scale, O1 output home).

**Commands.** If `.dev-kit/config.yml` exists (written by `dk:init`), use its `commands.check` (else `commands.test`) and `base_branch` in place of `make check` and `main` below. Without the file, or for a value it does not have (`dk:ticket` can write a `config.yml` with only a `ticket:` section), do not guess: use the base branch only when `git symbolic-ref --short refs/remotes/origin/HEAD` names it (else a local `main` that exists), and the check command only when the repo has it (a `check` target in the `Makefile`, a `test` script in `package.json`, or a test command its README gives). If either is missing, stop before changing anything and tell the user to run `/dk:init` first: a wrong base branch reviews the wrong diff, and a wrong command reports a check that never ran. If `.dev-kit/baseline.md` lists known failures, a check passes when no test fails outside that list; report new failures as blockers and newly passing tests separately.

**Graph (rule G1).** If `.codegraph/` or `.code-review-graph/` exists, follow `${CLAUDE_PLUGIN_ROOT}/rules/graph-playbook.md`: §1 once per session, then the sections the steps name. Summaries only (`jq -r '.summary'`). No index → skip.

**Standards (rule T1).** From the repo root run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/list_standards.py` (run it, do not read it) and read in full every file it prints; do not list `.dev-kit/standards/` yourself (its files sit one folder down, by topic, so a glob or `ls` there shows only folders). It takes the project files under `.dev-kit/standards/`, the team folder `standards.team` and the kit ids `standards.kit` in `.dev-kit/config.yml`, leaves out `standards.disable`, and with paths, or `--diff <base>` for the files changed on the branch, keeps only files whose `applies_to` matches one of them: run it once before planning, and again with the files you will touch once you know them (reviewing a branch: `--diff` and `base_branch`). Skip the items it prints as `skip item:`. On conflict: project > team > kit. While planning apply `## Design`; while writing code apply `## Implement`. List the standards you applied in the report, and name each `no file:` line it prints under the standards (a renamed or removed id is not skipped silently) and each `note:` line under the open questions. It prints `# none` → skip.

**Branch.** Before the first commit, if HEAD is on `main` or detached, create a feature branch (`git switch -c <short-name>`) and commit there; never commit on `main`: `dk:pre-pr-check` reviews `main...HEAD`, which would then be empty, so the work would get no review and no verdict. Large work gets its branch from part `using-git-worktrees`.

## Output

**Outputs** (rule O1). Everything this skill writes goes under `.dev-kit/`. Finish with `.dev-kit/reports/<short-name>.md` filled from `${CLAUDE_PLUGIN_ROOT}/templates/report.md`; keep it short, it is for a human reader. Severities use the dev-kit scale `blocker` / `major` / `minor` (rule S1). Run subagents in the foreground and wait for them in this turn; never schedule wakeups, loops or background waits (rule F2). End the final reply with: what was done, the verdict, and the report path.

## Steps

### 1. Clarify
- If `.dev-kit/specs/<feature>.md` already has `Status: agreed` (written by `dk:brainstorm`), use it and go to step 3.
- If the card is ambiguous, Read part `grilling` and resolve the questions with the user in its rounds: the whole frontier per message, each question numbered with a recommended answer.
- If the story introduces new domain terms, also Read part `domain-modeling`.
- When no one can answer (headless run), choose the most reasonable option and mark it as an assumption.

### 2. Spec
Write the spec to `.dev-kit/specs/<feature>.md` from `${CLAUDE_PLUGIN_ROOT}/templates/spec.md` (goal, rules, interface, acceptance criteria, out of scope, **Decisions**: each question, the answer, decided by user or "assumption").

### 3. Implement
Rule C1 (G1: playbook §2/§3 when the story changes existing code; §6 for large work):
- small work → implement here, test first, commit per behaviour.
- Large work → parts `writing-plans`, `using-git-worktrees`, `subagent-driven-development`; stop SDD before its `finishing-a-development-branch` step: the gate in step 4 comes first.

### 4. Pre-PR check
Run skill `dk:pre-pr-check`, also for a small diff: do not review the diff yourself instead. Its step 3 already picks self-review for a small diff, and its step 6 runs `check_report.py`, which a review of your own skips.
- Large work: run it in the worktree, on the feature branch, before anything is merged. Then copy its report (and `pr-body.md` on GO) to `.dev-kit/reports/` of the main checkout. On GO, part `finishing-a-development-branch`: present its options, the choice is the user's; with no one to answer, keep the branch (its option 3) and name it. On NO-GO, leave the branch unmerged and say so.
