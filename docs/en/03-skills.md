English | [Tiếng Việt](../vi/03-skills.md) | [简体中文](../zh-CN/03-skills.md) | [日本語](../ja/03-skills.md)

# 3. Skills

The four controllers share the same behavior blocks before their own steps:

| Block | Meaning |
|---|---|
| **Parts** | Read a part only when a step mentions it; parts are not skills |
| **Rules** | Apply the rules that are on in `rules/RULES.md`: F1, F2, C1, C2, B1, G1, T1, S1, O1, H1 (only with a home of several repos), and R1 in pre-pr-check ([04](04-rules.md)) |
| **Graph** | If the repo has a code graph, use it per rule G1; if not, skip |
| **Commands** | Take the check commands and base branch from `.dev-kit/config.yml` if it exists; otherwise the repo's default branch (`origin/HEAD`, else `main`) and its test command, and stop with "run `/dk:init`" when either cannot be found |
| **Outputs** | Everything is written into `.dev-kit/` (rule O1); finish with a report per `templates/report.md`; severity uses the blocker/major/minor scale (rule S1) |

The examples below are **illustrations, not run** on your repo. Real examples are in the lab, see [06](06-evidence.md).

---

## 3.1 `dk:init`

**Started by you only** (since 1.14.0): type `/dk:init` (`$dk:init` in Codex). It writes `.dev-kit/`, runs the whole test suite and may install tools, so the agent and other skills do not start it on their own (`disable-model-invocation`, and `allow_implicit_invocation: false` for Codex); a controller that needs it tells you to run it.

**Use when:** using dev-kit for the first time on a machine or a repo; to re-check the setup; or to re-run one part: `dk:init index` (for example in a new worktree), `dk:init baseline`, `dk:init standards`, `dk:init standards <a rule in words>` (adds one item), `dk:init ticket` (connect or change the kanban board), `dk:init constraints`.

**Principles:**
- **Probe first, then ask one question at a time.** Each question shows what the agent found, then lettered choices: `A` is the recommended answer, spelled out, and the last line is "Other" for your own answer (through the CLI's choice tool when it has one, such as Antigravity `ask_question`, Copilot `ask_user` or omp `ask`). "default" and "skip" always work. It never asks what the code already answers.
- A re-run only checks and fills in what is missing; it does not overwrite existing files.
- Installing anything or changing anything outside the repo requires asking first.
- `.dev-kit/` is personal: nothing it creates is committed, and it never edits a tracked file such as `.gitignore`.

**Steps and questions, in order** (at most six questions in a full run: commands, indexes, a large test suite, a red baseline, the standards read-back, whether you use a kanban board; a yes to the last adds up to three more):
1. **Graph tool:** checked with `scripts/graph.py check`. *Question only if Graphify is missing:* install it? If you decline, it continues with "G1 off". It never runs Graphify's own `install` or `hook` commands (they register skills, hooks and instruction files).
2. **Probe, no questions:** commands, base branch, stack, what the linters already enforce, files already tracked under `.dev-kit/`, the project's own `GLOSSARY.md`, `docs/adr/`, `CONSTRAINTS.md`.
3. *Question:* **commands and base branch** (confirm or correct). The base branch is checked against where recent pull requests merge, not only `origin/HEAD`; when they differ it is asked as a choice with dates and commit counts. Then it creates `.dev-kit/` with a `.gitignore` containing `*` and writes `config.yml`. When this machine's default runtime is not the version the repo asks for, the switch goes into each command, so that it works in any session.
4. *Question:* **graph indexes** (default yes; the expected size, about 0.16 MB and 0.6 MB per indexed source file). Index folders that still show in `git status` go to the repo's exclude file (`git rev-parse --git-path info/exclude`, shared by all worktrees); `.dev-kit/` is never added there.
5. **Baseline:** with 500 or more test files, it first asks whether to run the tests now (Recommended) or **measure later** (baseline `not-measured`; run `dk:init baseline` when convenient). Otherwise it runs tests and build once, saving the output to `.dev-kit/baseline-test.log` and `.dev-kit/baseline-build.log`. *Question only if red:* **accept as a known baseline** (Recommended) or **stop** (fix first), written to `.dev-kit/baseline.md`; from then on a run fails only when a test **outside** that list fails (rule B1). If the tests **could not run** (package restore, authentication, a missing service), it retries once with the runtime version the repo names, then asks whether to **fix it now** (Recommended: it says what you have to do, then runs the baseline again), continue with the baseline marked `not-measured`, or stop. Without tests that run, `dk:story-runner` cannot work test first. When nobody can answer it continues; rerun `dk:init baseline` once the environment works.
6. **Standards:** probe, draft, one question for your own rules, one checklist read-back (below). Spec: [`skills/init/references/standards.md`](../../skills/init/references/standards.md).
7. *Question, optional:* **kanban board.** Do you use one for this repo? No, or later: nothing is written. Yes: Azure DevOps or Jira Cloud, then which board (org and project from the git remote for you to confirm, or the link of any one ticket), written to `ticket:` in `config.yml`; then a sign-in check, and if you are not signed in, steps to do it now or later in your own terminal. A repo that is already connected is not asked. Same steps as `dk:ticket`: [`connect.md`](../../skills/ticket/references/connect.md).
8. **Report** `.dev-kit/init-report.md`, and a check that `git status` is unchanged.

**Standards** (design: [09](09-init-and-standards.md)). Rules are written only for what the agent cannot learn from the code while it works a card, or has been seen to get wrong; never naming, style, file placement or what a tool already enforces. This is one pass with two questions: your own rules, then the checklist.
- **Probe, no questions,** graph first when indexed: in-house libraries (internal packages, how many files use them against framework controls, what recent files use, their component list); paths new code must go through (a backend-call wrapper, a permission-key map, a config accessor) when an agent could plausibly bypass them; changes that go together, from `scripts/history_scan.py` (files that change together, files that change whenever a file is added to a folder); what the linter, compiler and CI enforce; and the kit files whose `applies_to` matches, with each item's trigger looked up (an item whose trigger is shown to be absent is not offered and goes to `standards.disable`).
- **Your own rules, one open question:** any rules you want for this repo, not only about code (commit author and message form, branches, PRs, language, folders not to touch), as many as you like in one answer. The agent drafts each as an item, checks it against the repo (how many places follow it, whether a tool or neighbouring code already covers it, how a reviewer can check it) and shows it ticked in the read-back. "None now" is a valid answer.
- **One read-back:** a checklist with the recommended items ticked (☑) and the others not (☐), each with its ID, a few words, the evidence and, for repo items, severity and file; grouped as your own rules, found in the code, from the kit, Do not flag. `A` writes as ticked; `B` stops; Other takes `+ID`/`-ID` (`file#ID` when an ID repeats), a Do-not-flag line in words, or one more rule in your own words. Headless runs take `A`.
- **Suggestions you confirm:** the probe also looks for the folders that hold shared code (the rule names where to search), tools that report only after the PR is open (a scanner, a review bot), and how PRs are written here (template, recent merged PRs when a signed-in command-line tool can read them). What the repo proves is ticked; what is only a habit of past PRs is marked `habit` and not ticked.
- **Severity and Do not flag are drafted, not asked:** blocker when data is written wrongly or a contract breaks, major when a user sees wrong behaviour, minor otherwise; the Do-not-flag list comes from what the tools enforce and the kit files kept.
- **Written and checked:** items go into the topic file of what they are about, with IDs (the topic's letter and a number: `A` architecture, `C` coding, `U` ui, `O` ops…; `V` for a review-only check); `scripts/check_standards.py` checks the files and the agent fixes them until it prints OK.
- **Later additions:** `dk:init standards <a rule in words>` adds one item the same way, for example after a review finds something the agent keeps getting wrong.

**Kit standards** (all `experimental` until measured on new bugs): `review/finding-quality` (always on), `coding/review-basics`, `security/basics` (OWASP Top 10:2025, ASVS 5.0), `testing/basics`, `ui/forms-and-actions` (WCAG 2.2).

**`CONSTRAINTS.md` versus standards.** Both are optional parts of your setup, but they answer different questions:

| | Standards (`.dev-kit/standards/`) | `CONSTRAINTS.md` |
|---|---|---|
| Answers | How is code written in this repo? | How good must a change be before it ships? |
| Content | Rules the agent cannot guess, by topic, with IDs (for example "use the in-house controls") | Numbers with the command that checks each (for example "zero type errors: `tsc --noEmit`", "changed lines ≥ 80% covered"), a floor that always applies (no new `@ts-ignore`, stubs, skipped tests, secrets), agreed exceptions |
| Used when | Planning, coding and review | `dk:pre-pr-check` step 1: a change that breaks it is a blocker |
| Purpose | Code that fits the repo | The agent cannot quietly lower the bar to get green |

Without `CONSTRAINTS.md`, `dk:pre-pr-check` still flags new skips, suppressions, deleted asserts and weakened thresholds in the diff. The file adds numeric gates for dimensions the repo does not check yet (coverage, type errors, security scans, performance or accessibility budgets). It is not part of `dk:init`: run `dk:init constraints` when you want it. It costs up to four questions (which dimensions, block or warn, target numbers or "measure today and hold", slowest acceptable check) and possibly a tool to install, always asked first. Its benefit has not been measured in the dev-kit lab. The interview comes from the `constraint-driven-development` part (agent-skills).

**Outputs:** `config.yml`, the `.dev-kit/` directory, the standards you chose, the init report and the graph indexes; `.dev-kit/CONSTRAINTS.md` with `dk:init constraints`. Nothing to commit.

---

## 3.2 `dk:bug-fixer`

**Use when:** a bug ticket, including performance bugs (something got slower after a change).

**Steps:**
1. **Reproduce and find the root cause.** For a hard bug or a performance bug, read the `systematic-debugging` or `diagnosing-bugs` part and follow it. `scripts/history.py <file>` then shows which tickets changed the file before, with their ticket, spec and report, so an earlier decision or a half-finished fix is known before the new one. When the cause sits in something that cannot run on the machine (a device, a browser or input method, another service), the reproduction is only a model of it: the skill lists the ways it could behave (those that give the symptom and those that work today) in the **Reproduction** table of the report, tests each one before and after the fix, and says with the verdict that the real thing is not confirmed.
2. **List who uses the code** it will change (`scripts/graph.py users`, templates included), then **write a regression test** that fails for the right reason → fix at the root cause → test goes green.
3. **Run the check commands.** Commit on a feature branch (on the base branch it creates one first); the message states the root cause.
4. **Run `dk:pre-pr-check`.**

**Outputs:** a fix commit with its test, a report, the pre-pr-check result.

**Not included:** a separate reproduction subagent or fix subagent (an older version had them; the lab showed they only cost more), and no worktree.

```mermaid
flowchart LR
    A["Reproduce + root cause"] --> B["Red test"] --> C["Fix → green"] --> D["Checks + commit"] --> E["dk:pre-pr-check"]
```

**Example (illustration):** ticket "An order with 2 promotions has its goods total drop to 0".
- The agent finds code that sums the percentages of all promotions, while the rule is to take only the highest promotion.
- It writes a test with two promotions, 60% and 50% (red), changes the code to `max`, runs the checks, and commits "fix: promotions must not stack".
- pre-pr-check: the diff is small, so it does a self-review and writes the report.

---

## 3.3 `dk:story-runner`

**Use when:** a feature/story ticket.

**Steps:**
1. **Clarify.** If the ticket is ambiguous, read the `grilling` part and ask you in rounds: every question it can ask now, numbered, each with a recommended answer. If there are new business terms, also read the `domain-modeling` part. Only when nobody can answer (headless run) does it pick a reasonable option itself and mark it as an assumption.
2. **Write the spec** `.dev-kit/specs/<feature>.md` per `templates/spec.md`: goal, rules, interface, acceptance criteria, out of scope, and a **Decisions** section (question, answer, who decided or "assumption").
3. **Implement test first** (part `test-driven-development`), one behavior of the acceptance criteria at a time: write its test, run it and see the assertion fail, write just enough code, see it green, commit. Each behavior gets a row in the report's **Test first** table (test, the failure quoted, commit), written by `test_first.py` right after its commit, and `check_report.py` rejects a report without it. Types, migrations, translations, configuration and pure layout need no test of their own. The split follows rule C1: Before it changes existing code it looks up the tickets that changed the file (`scripts/history.py`) and everything that uses it (`scripts/graph.py users`). Before writing a new component, directive or helper it searches the repo for one that already does it, other features included, and says on the report's **Shared code** line what it reused or why its own is needed.
   - **Small work:** the cycles run right in the session, on a feature branch: on the base branch it creates one before the first commit, since an empty `<base>...HEAD` leaves pre-pr-check nothing to review.
   - **Large work** (more than 3 tasks or several modules): use the parts in order: `writing-plans` → `using-git-worktrees` → `subagent-driven-development`, stopping before SDD's own finishing step.
4. **Use the screen**, when the diff changes one: open it, do each action of the acceptance criteria with a real pointer and keyboard, look at screenshots, and fix what is wrong with a test first (`rules/ui-check.md`). The report has a **UI check** line; `check_report.py` does not accept "no screen changed" when the diff has screen files. If it cannot be opened, the line says why and you are asked to try it.
5. **Run `dk:pre-pr-check`.** For large work it runs in the worktree, on the feature branch, before anything is merged; only on GO does `finishing-a-development-branch` offer its options (merge, PR, keep the branch) and you choose; with nobody to answer, the branch is kept.

```mermaid
flowchart TD
    A{"Ambiguous ticket?"} -- "Yes" --> G["grilling (+ domain-modeling)"] --> S
    A -- "No" --> S["Spec + Decisions"]
    S --> Z{"Large work?"}
    Z -- "No" --> D["Work in the session, tests first"]
    Z -- "Yes" --> P["writing-plans → worktree → SDD"]
    D --> PP["dk:pre-pr-check"]
    P --> PP
    PP -- "GO, large work" --> F["finishing (merge back)"]
```

**Example (illustration):** ticket "A customer enters a discount code at checkout".
- grilling asks: one code or several per order, deducted before or after tax, and what to show for an invalid code.
- The spec records the answers in Decisions.
- It is small work (1 module), so it is done in the session: a test per rule, a commit per behavior; at the end it runs pre-pr-check.

---

## 3.4 `dk:code-refactor`

**Use when:** a tech-debt ticket: split, merge or move modules **without changing behavior**.

**Steps:**
1. **Fix the new interface.** If the boundaries are unclear, read the `codebase-design` part.
2. **Write characterization tests first**, at the public interface, pinning current behavior for every input. Pin behavior that looks like a bug too: record it in the report as "suspect bug" and **do not fix** it during the refactor.
3. **Follow rule C1:** for small work, move in small steps inside the session, check after each step, commit each step (on a feature branch, created first when on the base branch). For large work, use the SDD parts as story-runner does.
4. **Run `dk:pre-pr-check`.** The review checks "no behavior change" and the interface you fixed.

**Why pin even behavior that looks like a bug:** in the lab, a refactor ticket is graded by comparing behavior before and after on 300 random inputs. If you "fix a bug while you are there" during the refactor, behavior changes, and the reviewer cannot tell which part is the refactor and which is the bug fix.

---

## 3.5 `dk:pre-pr-check`

**Use when:** the branch is done and a PR is about to be opened. The other three controllers call it at the end on their own; you can also call it directly for a branch written by a person.

**Report-only mode:** if the request says "do not change code", it changes no file outside `.dev-kit/` and skips step 4; it still writes the report, and removes a stale PR body on NO-GO.

**Steps:**
1. **Run the check commands right now** and keep the output as Evidence. An empty diff (on the base branch itself, or already merged) stops the run: nothing to review, no verdict. The review covers HEAD; uncommitted changes are left alone and named in the report; the checks then ran on them, not on HEAD, so the verdict is NO-GO until you commit them, and it asks you before fixing anything while they are there. A test that fails outside the baseline is run once on the base branch: it fails there too → recorded as known and named in the report; it passes there → a new failure, or, when it tests nothing you changed, a question to you. That one run (`.dev-kit/base-test-<sha>.log`) decides; it does not keep rerunning an unstable test, and `check_report.py` rejects a "known" test that the log does not show failing and you did not accept. A new failure, or a check that cannot run, makes the verdict NO-GO on its own. Read `git diff <base branch>...HEAD` for signs of lowered standards: new tests skipped, `noqa`/`ts-ignore` added, asserts removed, thresholds lowered.
2. **Pick the review level per rule C2:**

   | Level | When | What it does |
   |---|---|---|
   | Self-review | Diff ≤ 2 files and < 50 lines (measured with `git diff --shortstat`) | Read the `code-review` part and apply its two axes yourself; spawn no subagent |
   | 1 reviewer | Everything else | 1 general-purpose subagent that reads the `code-review` part |
   | 4 reviewers | You ask for it, or the diff touches auth/permissions, secrets, personal data, migrations, config/env | In parallel: 2 `code-review` reviewers (one axis each), `dk:security-auditor`, `dk:test-engineer` |

   Each reviewer receives the diff range, the spec/issue text and, with a code graph, the files outside the diff that use a changed function (the diff does not show them; the reviewer opens each one). It returns `file:line | blocker/major/minor | reason`. `check_report.py` rejects a self-review of a larger diff, unless you asked for it.
3. **Merge the results** into one table on the blocker/major/minor scale. If any blocker is still open, or a check failed, `Verdict: NO-GO`; otherwise `GO`. A certain finding that leaves an acceptance criterion unmet is a blocker, and the report says for the criteria whether all are met.
4. **If there are blockers:** read the `receiving-code-review` part, fix with evidence (or push back with a reason), commit each fix, and go back to step 1. Fixes of a blocker, a major or a failing check are then read by one more reviewer (range: last reviewed commit to HEAD). At most 2 rounds; what the last review finds stays open in the report instead of being fixed unread. `check_report.py` rejects GO when such a fix is newer than the `Last review` commit.
5. **Report with the findings table.** On GO and unless in report-only mode, write `.dev-kit/reports/<name>.pr-body.md` per the `pr` part (Summary / Evidence / Merge Danger), with Evidence being the output of step 1.

**Example (illustration):** a "partial refund" branch touches permissions and personal data, so it runs 4 reviewers. The result is NO-GO with these blockers:
- a non-staff role can still issue refunds;
- a refund can be repeated many times;
- rounding goes up instead of down;
- the customer's email leaks into the audit log.

It comes with a file:line table and a drafted PR body.

---

## 3.6 The two persona agents

| Agent | What it checks | Source |
|---|---|---|
| `dk:security-auditor` | OWASP, secrets, authentication/authorization, dependencies with CVEs | agent-skills |
| `dk:test-engineer` | Coverage, edge cases, error paths; whether tests really check the right rule | agent-skills |

They are spawned only when pre-pr-check picks the 4-reviewer level. A persona does not call another persona.

---

## 3.7 `dk:brainstorm`

**Use when:** you have an idea but not yet a clear card, and want to compare approaches and agree on a design before any code. It is not a controller: it writes no code, makes no commit and no report.

**Steps:**
1. **Look at what the idea touches** (files, docs, recent commits; with a code graph, a map of the repo first). An idea that spans several independent subsystems is split; one at a time.
2. **Clarify** with the `grilling` part (and `domain-modeling` for new terms).
3. **Propose 2–3 approaches** with trade-offs, the recommended one first; you choose.
4. **Present the design section by section**, each confirmed before the next.
5. **Write the spec** `.dev-kit/specs/<feature>.md` per `templates/spec.md`, `Status: draft`; the chosen approach and the rejected ones go into Decisions.
6. **Self-review** the spec (placeholders, contradictions, scope, ambiguity), then you review the file; on approval it becomes `Status: agreed` and it offers `dk:story-runner`.

`dk:story-runner` uses a spec that is already `agreed` and goes straight to rule C1. Adapted from Superpowers' `brainstorming` ([UPSTREAM.md](../../UPSTREAM.md)).

```mermaid
flowchart LR
    A["Context"] --> B["grilling"] --> C["2–3 approaches"] --> D["Design by section"] --> E["Spec (draft)"] --> F["Self-review + your review"] --> G["Status: agreed → dk:story-runner"]
```

---

## 3.8 `dk:ticket`

**Use when:** you have a ticket on Jira Cloud or Azure DevOps and want it in the repo as the card for a controller, or want "my open bugs" pulled at once. It is not a controller: it only reads the board and writes `.dev-kit/tickets/`; it does not triage or change code, and no existing skill changes because of it.

**Steps:**
1. **Board settings:** a full link is fetched at once; afterwards, if `.dev-kit/config.yml` has no `ticket:` section, it writes one from the link and tells you. For a bare key or a filter in a repo with no board yet, it first connects one with you, as `dk:init ticket` does; it does not guess the board.
2. **Credentials:** `scripts/ticket.py check`; Jira uses an API token you store with `ticket.py login jira` in your own terminal, Azure DevOps uses `az login` (or a PAT). Images whose link points outside the board are downloaded without the token; internal addresses (localhost, LAN) are not blocked.
3. **Fetch** by link or key, or **query** with JQL / WIQL written from your words. Each ticket keeps what the board shows: the sections in the order of the real form (the Azure DevOps layout is read, since organisations customise it), images where they appear, links (related items, PRs, commits), attachments and comments in the board's order. A Task or Sub-task under a story is written into the story's file, after the story's own content, with a section of its own and the story's children. For a sprint or team in your words it looks up the board's own names first (`ticket.py names`), and it says when a filter matches more tickets than it fetched. Tickets go into one folder per Feature or Epic (`1100-checkout/1200/`; without one: `no-feature/`), and the index has one table per group. `ticket.group: sprint` groups by sprint, `none` does not group. A ticket fetched before stays where it is, so paths in specs and reports keep working. A whole group folder can be the card for `dk:story-runner`.
4. **Translation** on request (`ticket.<lang>.md`, the original stays the source of truth; a changed ticket marks it stale).
5. **Next skill:** Bug → `dk:bug-fixer`, story → `dk:story-runner` (or `dk:brainstorm` when it is too thin), tech debt → `dk:code-refactor`, otherwise it asks; `ticket.types` overrides. For one ticket it offers to run it with the file as the card.

```mermaid
flowchart LR
    A["Link / key / filter"] --> B["check credentials"] --> C["ticket.py fetch | query"] --> D[".dev-kit/tickets/GROUP/KEY/ticket.md"] --> E["translate? (optional)"] --> F["next: dk:bug-fixer | story-runner | ..."]
```

