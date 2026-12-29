---
name: pre-pr-check
description: Final gate before a PR. Use when a branch is finished and must be verified and reviewed against main.
---

# pre-pr-check

## Before you start

**Harness.** Written for Claude Code, which replaces the plugin-root variable below with the dev-kit folder. If you see `${CLAUDE_PLUGIN_ROOT}` literally, your harness did not replace it: the dev-kit folder is two levels above this SKILL.md after resolving symlinks (the folder that contains `rules/RULES.md`). Read every `${CLAUDE_PLUGIN_ROOT}/…` below as a path in that folder, and first read `harness/<your harness>.md` there (`codex`, `copilot`, `opencode`, `antigravity`, `omp`): it maps `dk:<skill>`, subagents and the review agents to your tools.

**Parts.** Steps name *parts*: playbooks at `${CLAUDE_PLUGIN_ROOT}/parts/<name>/SKILL.md` (absolute path). Read a part only when a step names it; relative paths inside a part resolve against that part's folder, so `../../rules/…` inside a part means `${CLAUDE_PLUGIN_ROOT}/rules/…`. Parts are not skills.

**Rules.** Apply the rules marked **on** in `${CLAUDE_PLUGIN_ROOT}/rules/RULES.md` (F1 flow ownership, F2 finish in this turn, C1 direct path, C2 review depth, B1 known failures, G1 graph tools, R1 finding quality, T1 standards, S1 severity scale, O1 output home).

**Commands.** If `.dev-kit/config.yml` exists (written by `dk:init`), use its `commands.check` (else `commands.test`) and `base_branch` in place of `make check` and `main` below. A local base branch can be behind its remote, which puts other people's commits in the diff: when `git rev-list --count <base_branch>..$(git merge-base origin/<base_branch> HEAD)` prints more than 0, use `origin/<base_branch>` in place of `main` in every command below (no fetch needed). Without the file, or for a value it does not have (`dk:ticket` can write a `config.yml` with only a `ticket:` section), do not guess: use the base branch only when `git symbolic-ref --short refs/remotes/origin/HEAD` names it (else a local `main` that exists), and the check command only when the repo has it (a `check` target in the `Makefile`, a `test` script in `package.json`, or a test command its README gives). If either is missing, stop before changing anything and tell the user to run `/dk:init` first: a wrong base branch reviews the wrong diff, and a wrong command reports a check that never ran. If `.dev-kit/baseline.md` lists known failures, a check passes when no test fails outside that list; report new failures as blockers and newly passing tests separately. A test that fails outside that list, in any run of the check command from the first one on: do not run the suite or the test again to see whether it is unstable, not here and not on the base branch. Do what "A test fails outside the baseline" in step 1 of `${CLAUDE_PLUGIN_ROOT}/skills/pre-pr-check/SKILL.md` says (one run on the base branch, its log kept for the gate).

**Graph (rule G1).** Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py ready` once per session. `ready` → follow `${CLAUDE_PLUGIN_ROOT}/rules/graph-playbook.md` at the sections the steps name. `no code graph` → skip.

**Standards (rule T1).** From the repo root run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/list_standards.py` (run it, do not read it) and read in full every file it prints; do not list `.dev-kit/standards/` yourself (its files sit one folder down, by topic, so a glob or `ls` there shows only folders). It takes the project files under `.dev-kit/standards/`, the team folder `standards.team` and the kit ids `standards.kit` in `.dev-kit/config.yml`, leaves out `standards.disable`, and with paths, or `--diff <base>` for the files changed on the branch, keeps only files whose `applies_to` matches one of them: run it once before planning, and again with the files you will touch once you know them (reviewing a branch: `--diff` and `base_branch`). Skip the items it prints as `skip item:`. On conflict: project > team > kit. While planning apply `## Design`; while writing code apply `## Implement`. List the standards you applied in the report, and name each `no file:` line it prints under the standards (a renamed or removed id is not skipped silently) and each `note:` line under the open questions. It prints `# none` → skip.

## Output

**Outputs** (rule O1). Everything this skill writes goes under `.dev-kit/`. Finish with `.dev-kit/reports/<short-name>.md` filled from `${CLAUDE_PLUGIN_ROOT}/templates/report.md`; keep it short, it is for a human reader. Severities use the dev-kit scale `blocker` / `major` / `minor` (rule S1). Run subagents in the foreground (Claude Code: `run_in_background: false` on every Agent call, its default is background) and wait for them in this turn; never schedule wakeups, loops or background waits (rule F2). End the final reply with: what was done, the verdict, and the report path.

## Steps

**Mode.** If the request says not to change code, run *report-only*: never edit files outside `.dev-kit/` and skip step 5; the report is still written, and a stale PR body of this branch is still deleted on NO-GO.

### 1. Checks and a lowered bar
- `git diff --shortstat main...HEAD` is empty (on `main` itself, or the work is already merged) → stop: nothing to review, so no review, no report and no verdict; say so in the final reply.
- The review and report cover HEAD. Run `git status --porcelain` first: changes outside `.dev-kit/` are not in HEAD. Never stash, commit, discard or hide them (no edits to `.gitignore` or `.git/info/exclude`); go on, and name them on the Tree line of Review setup. Files the check itself writes that the repo does not ignore (such as `__pycache__/`) count too: name them and suggest the user ignores them in the repo. The checks run with them, so they say nothing about HEAD: the verdict is NO-GO until the changes are committed (or set aside by the user) and the checks run again.
- Run the check command now; keep the output as Evidence. A check that fails outside the baseline, or cannot run, goes in Commands run as `FAIL: …` or `NOT RUN: …`. It is not a finding (R6 drops what CI catches): it makes the verdict NO-GO on its own.
- **A test fails outside the baseline** (the same goes for a lint or type error in a file the branch did not change): find out once whether the base branch fails it too, instead of rerunning or debugging it here. If the check command is a chain that stopped there, run its remaining commands one by one.
  - A test the branch added or changed has nothing to compare with: it is a new failure.
  - Otherwise look in `.dev-kit/base-test-<short SHA of the merge base>.log`. No such file → run the check command **one time** on the base branch, in a temporary worktree outside the repo (`git worktree add --detach <tmp dir> $(git merge-base main HEAD)`, `node_modules` or its like linked from this checkout, output to that file), then remove the worktree. If the command cannot run there, say so and treat the test as passing on the base branch.
  - That one log decides for the whole branch. Do not run the suite or the test again on either side to see whether it is unstable, and do not change the page, the order or the machine to make it fail: that costs many runs, and whether to live with an unstable test is the user's choice.
  - *Fails there too* → not caused by this branch. Add it to `.dev-kit/baseline.md` under `## Also failing on the base branch` (`<test name> — <date>, base <short SHA>`, one line per test; `check_report.py` looks the name up in the log; create the file from `${CLAUDE_PLUGIN_ROOT}/templates/baseline.md` if needed), count it as known in Commands run ("61 failed (60 known, 1 known on the base branch)"), and name it under the open questions, saying so if it tests code this branch changed.
  - *Passes there* → one pass does not clear the branch, and one failure here may still be chance. If it tests code this branch changed, it is a new failure. If not, **ask** the user, with the test name and its message: `A` (Recommended) treat it as a new failure and find the cause, or `B` accept it as unstable; on `B`, record it like the case above with "accepted by the user" in place of the base commit. With no one to answer, the row stays `FAIL`, the verdict is NO-GO and step 5 leaves it alone: name it in the final reply as the user's decision.
- The branch changes a screen and the report has no **UI check** line with real actions (another controller, or no report yet) → do the check of `${CLAUDE_PLUGIN_ROOT}/rules/ui-check.md` now and write the line. Fixes in step 5 that touch the screen: repeat the actions they affect.
- Look at `git diff main...HEAD` for a lowered bar: new skips, suppressions, deleted asserts, weakened thresholds.
- If `.dev-kit/CONSTRAINTS.md` (or the project's own `CONSTRAINTS.md`) exists, also check the diff against its floor and numbered rules; a change that breaks one is a blocker.

### 2. Graph first
- Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py review --base main` (rule G1); it refreshes the graph, or builds it in a worktree of a checkout that has one. Do not infer from file listings that there is none.
- `graph review: …` → save the whole output (changed functions no test names, files outside the diff that use a changed function) as `.dev-kit/reports/<name>.graph.txt`: every reviewer prompt in step 3 names this file, `dk:security-auditor` and `dk:test-engineer` included. Its first line goes into Review setup as printed, untranslated.
- `graph review failed: …` or `no code graph` → write that line in Review setup and go on; `check_report.py` rejects `no code graph` when this checkout or the main one has a graph.

### 3. Review depth (rule C2), from numbers
Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_report.py --depth main`: it prints the size of the diff and the least depth allowed. List the touched files, check them against C2's triggers, and pick the depth from that, not from impression. Report-only runs and headless runs get the same depth. **Never lower the depth to save cost**; if you think a lower depth is enough, ask the user.
- *Self-review*: Read part `code-review` and apply both axes yourself (its self-review mode: no sub-agents).
- *One reviewer*: one general-purpose subagent told to Read part `code-review` and act in the reviewer role "both axes".
- *Four reviewers* (one turn, in parallel): two general-purpose subagents with part `code-review` in the roles "Standards axis only" and "Spec axis only", plus `dk:security-auditor` and `dk:test-engineer`.

Every reviewer (and you, in self-review) gets: the diff range, the spec (`.dev-kit/specs/…` or the issue text), the step-2 graph file, with the instruction to read it before the diff and to start the reply with its first line (`dk:test-engineer`: check each function it lists as not named by any test; the others: open every file it lists as outside the diff, at the line given, and say for each whether the changed behaviour is right there), `${CLAUDE_PLUGIN_ROOT}/standards/review/finding-quality.md` (rule R1), and the loaded standards (rule T1) whose `topic` belongs to its role, as paths, with the instruction to apply their `## Review`, `## Do not flag` and `## Severity` sections and cite rule ids:
- Standards reviewer: coding, architecture, process, ops · Spec reviewer: api, ui, data · `dk:security-auditor`: security · `dk:test-engineer`: testing · every reviewer: review (team and project review checks).
- The Standards reviewer (or whoever covers that axis) also looks at every component, directive, pipe, hook, validator or helper the diff **adds**: search the repo and the in-house libraries by what it does for one that already does it. A copy with no reason in the report is a finding: minor, major when the two behave differently for the user.
- One reviewer or self-review: all loaded topics. Reviewers return findings as `file:line | severity | confidence 0–100 | when it happens | rule id or — | finding`.

### 4. Merge and gate
- Deduplicate by location and defect.
- Drop findings that fail any condition of `finding-quality` (R1–R7) or have confidence < 50.
- Split the rest into **certain** (≥ 80) and **suspect** (50–79). Map other severity labels with rule S1.
- Any open certain `blocker`, a check that is `FAIL` / `NOT RUN` in step 1, or uncommitted changes on the Tree line → `Verdict: NO-GO`; otherwise `Verdict: GO`.

### 5. Fix, then review the fixes
Certain blockers and failing checks. If step 1 found uncommitted changes, ask the user before fixing (a fix commit could take theirs along); with no one to answer, fix nothing and leave the verdict as it is. Read part `receiving-code-review`, fix with evidence (or push back with reasons), commit each fix (only the files you changed). Then one round = both of these on HEAD:
- Step 1 again.
- **The fixes get their own review** when one of them closes a blocker, a major or a failing check: fixes break things too, and whoever wrote them does not see it. Refresh the step-2 graph file, then one reviewer subagent ("both axes"; at self-review depth, you) gets what step 3 lists, with `<last reviewed SHA>..HEAD` as its range, plus the findings being fixed. It says for each one whether it is really fixed, and what the fix broke. Merge by step 4. Fixes of minor findings alone need no review.

At most 2 rounds. What the review of round 2 finds is **not fixed any more**: it stays `open` in the report and is named in the final reply (an open blocker means NO-GO), so no fix of a blocker or major goes out unread. A Status `fixed` names its commit (`fixed a1b2c3d`), and the **Last review** line of Review setup names the HEAD the last review read.

### 6. Report and PR body
- Report from the template, including the required **Review setup** section; its Diff line is `git merge-base main HEAD`...`git rev-parse HEAD`, taken when you write the report.
- Write it after the last commit of the work: a later commit outside `.dev-kit/` makes the report stale.
- Then run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_report.py <report path> --base main` from the repo root; if it prints FAIL lines, fix the report (add the missing rule, re-tier the finding, fix the verdict; delete a finding only when its FAIL line says to drop it, a fixed one stays with its commit) and run it again until it prints OK (at most 3 tries; if still failing, say so in the final reply).
- **A FAIL about the review depth is not a wording problem:** the review itself is missing. Go back to step 3, run the reviewers, merge their findings (step 4), then check again. This needs no permission, and neither a NO-GO, a report-only run nor an earlier session that skipped them is a reason to leave it.
- On GO and unless report-only, a PR body next to the report, with the same short name: `.dev-kit/reports/<short-name>.pr-body.md`; on NO-GO write none and delete an earlier one of this branch (there is no PR to open). Leave the PR bodies of other branches, and an old `pr-body.md`, alone. The PR body follows part `pr` (Summary / Evidence / Merge Danger; Evidence = the check output from step 1). Project standards about PRs (language, length, sections, links) go before that template.
- **When the PR is opened in this session**, now or on a later request, first read the project's `process` standards again and follow them, also after the PR is open (for example, reading what a scanner comments on it). Opening a PR and pushing stay the user's decision.
