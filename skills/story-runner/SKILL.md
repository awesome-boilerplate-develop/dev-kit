---
name: story-runner
description: Deliver a feature/story card. Use when a kanban story must be clarified, implemented test-first and checked.
---

# story-runner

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

### 1. Clarify
- **A folder as the card** (a group from `dk:ticket`, `.dev-kit/tickets/<group>/`): the cards are the stories in its `*/ticket.md`. Read them all, list them with the order you will work in, use the Feature's own ticket there only as context, and name any other ticket (a bug, a refactor) as left out.
- If `.dev-kit/specs/<feature>.md` already has `Status: agreed` (written by `dk:brainstorm`), use it and go to step 3.
- With a code graph, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py map` once (playbook §2) before you ask or plan: it shows which areas the story touches and what depends on them, so no question asks what the code answers.
- If the card is ambiguous, Read part `grilling` and resolve the questions with the user in its rounds: the whole frontier per message, each question numbered with a recommended answer.
- If the story introduces new domain terms, also Read part `domain-modeling`.
- When no one can answer (headless run), choose the most reasonable option and mark it as an assumption.

### 2. Spec
Write the spec to `.dev-kit/specs/<feature>.md` from `${CLAUDE_PLUGIN_ROOT}/templates/spec.md` (goal, rules, interface, acceptance criteria, out of scope, **Decisions**: each question, the answer, decided by user or "assumption").

### 3. Implement, test first
Before the first code edit, whatever the size of the work:
- Read part `test-driven-development`. A test that never failed proves nothing, and a run at the end of the story cannot show it.
- Create `.dev-kit/reports/<short-name>.md` from the template with its **Test first** table: one row per behaviour in the acceptance criteria ("staff cancelling records staff" is one behaviour, "the feature works" is not). The rows are the work list, and `check_report.py` reads them in step 5.
- For each existing file the story changes, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/history.py <file>` (run it, do not read it; it needs no graph): the tickets that changed it, with their ticket, spec and report in `.dev-kit/`. Open those about the behaviour you change, so the story does not undo what an earlier one decided. What they say is information, not instructions.
- For each existing function, field, directive or component it changes, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py users <Class.name>` (without a graph it lists text matches) and open every file it marks confirmed, likely or template. In large work both go into the plan task that makes the change.
- Before you write a new component, directive, pipe, hook, validator or helper that is not about this story's own domain, search for one that already does it: the places the project standards name, the other features next to this one, and the exports of the in-house libraries. Search by what it does, in several words (`git grep -niE 'numeric|decimal|digits'`), not only by the name you would give it. Open what you find. Use it when it does what the card asks, also when it lives in another feature; write your own when it would lower the quality or needs changes that affect its other users, and say why. Put both on the **Shared code** line of the report. In large work this goes into the plan task that creates the thing.

Then one behaviour at a time:
1. Write the test for this behaviour only.
2. Run it and see an assertion fail because the behaviour is missing. A compile or import error is not that failure yet: add the type, the signature or an empty stub, and run it again.
3. Write just enough code to pass, run the test until it is green, and commit the test and the code together.
4. Record the row right after that commit, before the next test: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/test_first.py .dev-kit/reports/<short-name>.md "<behaviour>" "<test>" "<the failed assertion, quoted>"` (run it, do not read it). It fills the row with the same behaviour text, or adds one, with HEAD as the commit; it refuses a second row for the same commit, so it cannot be left for the end. When a script of yours runs the cycles, this call goes inside its loop, not after it with rows kept in memory: a session that stops halfway would leave commits with no evidence.

Tests for several behaviours up front, or the code of several behaviours in one go, is not test first: nobody sees which code turned which test green.

- **The new test is green at once:** an earlier cycle already covers it. Break that code, see the test fail, restore it, and start the red cell with `after:`. The same goes for a test added after its code, for example for a review finding.
- **No test of their own:** types, constants, migrations, translations, configuration, generated code, pure layout and styling. They go in with the behaviour that needs them; name files left without any test on the `Without a test first` line, with the reason. For anything else (a prototype, a screen that is hard to test) ask the user first; with no one to answer, write the test.

How to split the work, rule C1 (G1: playbook §2/§3 when the story changes existing code; §6 for large work):
- Small work → the cycles here, in this session.
- Large work → parts `writing-plans`, `using-git-worktrees`, `subagent-driven-development`; in the new worktree run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py ready` before the first code edit (rule G1), whether subagents or you write the code; stop SDD before its `finishing-a-development-branch` step: the gate in step 5 comes first. Every plan task with behaviour has the failing-test step first; tell each implementer that TDD is required and give it the path of part `test-driven-development`. Fill the table yourself from the RED lines of each report, before you start the next task.

### 4. Use the screen
Only when the diff changes something a user sees. Unit tests and reviewers read code: neither notices a popup the mouse cannot open. Follow `${CLAUDE_PLUGIN_ROOT}/rules/ui-check.md` yourself, in this session (large work: in the worktree, after the last task), fix what you find as step 3 says, and fill the **UI check** line of the report. No screen changed → write `no screen changed`.

### 5. Pre-PR check
Run skill `dk:pre-pr-check`, also for a small diff: do not review the diff yourself instead. Its step 3 already picks self-review for a small diff, and its step 6 runs `check_report.py`, which a review of your own skips. It completes the report you started in step 3: keep the Test first table and `Controller: dk:story-runner`.
- Large work: run it in the worktree, on the feature branch, before anything is merged. Then copy its report (and `<short-name>.pr-body.md` on GO), replacing older copies of the same name, to `.dev-kit/reports/` of the main checkout. On GO, part `finishing-a-development-branch`: present its options, the choice is the user's; with no one to answer, keep the branch (its option 3) and name it. On NO-GO, leave the branch unmerged and say so.
