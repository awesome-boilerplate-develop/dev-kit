English | [Tiếng Việt](../vi/03-skills.md) | [简体中文](../zh-CN/03-skills.md) | [日本語](../ja/03-skills.md)

# 3. Skills

The four controllers share the same behavior blocks before their own steps:

| Block | Meaning |
|---|---|
| **Parts** | Read a part only when a step mentions it; parts are not skills |
| **Rules** | Apply the rules that are on in `rules/RULES.md`: F1, F2, C1, C2, G1, T1, S1, O1, and R1 in pre-pr-check ([04](04-rules.md)) |
| **Graph** | If the repo has a codegraph/CRG index, use it per rule G1; if not, skip |
| **Commands** | Take the check commands and base branch from `.dev-kit/config.yml` if it exists; otherwise use `make check` or the repo's test command, and `main` |
| **Outputs** | Everything is written into `.dev-kit/` (rule O1); finish with a report per `templates/report.md`; severity uses the blocker/major/minor scale (rule S1) |

The examples below are **illustrations, not run** on your repo. Real examples are in the lab, see [06](06-evidence.md).

---

## 3.1 `dk:init`

**Use when:** using dev-kit for the first time on a machine or a repo; to re-check the setup; or to re-run one part: `dk:init index` (for example in a new worktree), `dk:init baseline`, `dk:init standards [found|kit|own]`.

**Principles:**
- **Probe first, then ask one question at a time, in a fixed order.** Each question shows what the agent found, then lettered choices: `A` is the recommended answer, marked "(Recommended)" and spelled out, `B`–`D` are real alternatives, and the last line is always "Other" for your own answer (through the CLI's choice tool when it has one, such as Antigravity `ask_question`, Copilot `ask_user` or omp `ask`; Antigravity adds its own "Write-in..." line for free text). It waits for your answer before the next one. "default" and "skip" always work. It never asks what the code already answers.
- A re-run only checks and fills in what is missing; it does not overwrite existing files.
- Installing anything or changing anything outside the repo requires asking first.
- `.dev-kit/` is personal: nothing it creates is committed, and it never edits a tracked file such as `.gitignore`.
- It contains no controller logic.

**Steps and questions, in order:**
1. **Graph tools:** checked with `scripts/install-graph-tools.sh --check`. *Question only if one is missing:* install it? If you decline, it continues with "G1 off". It never runs `codegraph install` or `code-review-graph install` (they register MCP, hooks and instruction files).
2. **Probe, no questions:** commands, base branch, stack, what the linters already enforce, files already tracked under `.dev-kit/`, the project's own `GLOSSARY.md`, `docs/adr/`, `CONSTRAINTS.md`.
3. *Question:* **commands and base branch** (confirm or correct). The base branch is checked against where recent pull requests merge, not only `origin/HEAD`; when they differ it is asked as a choice with dates and commit counts. Then it creates `.dev-kit/` with a `.gitignore` containing `*` and writes `config.yml`.
4. *Question:* **graph indexes** (default yes; the expected size, about 0.16 MB and 0.6 MB per indexed file, measured as 136 MB and 529 MB for ~850 files). Index folders that still show in `git status` (codegraph keeps its own `.gitignore` visible) go to the repo's exclude file (`git rev-parse --git-path info/exclude`, shared by all worktrees); `.dev-kit/` is never added there.
5. **Baseline:** runs tests and build once, saving the output to `.dev-kit/baseline-test.log` and `.dev-kit/baseline-build.log` so the suite never runs twice. *Question only if red:* **stop** (fix first) or **accept as a known baseline**, written to `.dev-kit/baseline.md`; from then on a run fails only when a test **outside** that list fails (rule B1). If the tests **could not run** (package restore, authentication, a missing service), it says so and asks whether to stop or continue with the baseline marked `not-measured` in `config.yml`; rerun `dk:init baseline` once the environment works.
6. **Standards in three stages** (below). First a *question:* **quick or detailed setup**: quick (Recommended) takes every Recommended line itself and asks once, with one read-back of everything it will write, shown as a checklist with the Recommended items ticked (☑) and the others not (☐); you change it with `+ID`/`-ID` (`file#ID` when an ID repeats in another file) or with one multiple-choice form per kit file, where ticking an item switches its mark; detailed asks group by group, with the loops for your own conventions and the `CONSTRAINTS.md` question. A red baseline is asked in both. Spec: [`skills/init/references/quick-setup.md`](../../skills/init/references/quick-setup.md); runs: [1.6.0](06-evidence.md#quick-setup-and-not-offered-items-on-omp-dev-kit-160), [1.7.0](06-evidence.md#pre-ticked-checklist-and-tick-forms-on-omp-dev-kit-170).
7. *Question:* **`CONSTRAINTS.md`** (optional, default no) → `.dev-kit/CONSTRAINTS.md`. Skipped when the project has its own. The question explains what the file adds for your repo (below).
8. **Report** `.dev-kit/init-report.md`, and a check that `git status` is unchanged.

**Standards in three stages** (design: [09](09-init-and-standards.md), section 9.6): what the scan found in your code, what the kit suggests, then what you add. Rules are written only for what the agent cannot know or has been seen to get wrong; never naming or style.
- **Probe first:** what the linter and compiler cover; the structure (layers, how data is reached, modules, exposed contracts, config, permission keys), found with the graph; in-house libraries (internal packages, how many files use them against framework controls, what recent files use, their component list); then the git history with `scripts/history_scan.py`: files that change together, files that change whenever a file is added to a folder, the kinds of file the repo keeps adding (newest and oldest of each), folders with no change for a year. A history under 20 commits is said to be too short and gives nothing.
- **One group per question, like a brainstorm:** the group's list in detail (every item: what it asks, why, where this repo hits it, with counts from commands the agent ran; each item says whether it applies to this stack, since a kit file is offered by its `applies_to` whatever the platform; kit files marked `validated` or `experimental`), written as a normal reply, never only as reasoning; the choices then name every item they keep or switch off with a few words on what it is, so the form alone is enough to choose; then a **Recommended** line with one reason per part. "default" accepts Recommended exactly as shown, "skip" takes nothing, or answer item by item. Everything kept belongs to this repo; there is no project-or-team question (one repo at a time for now). A claim like "X replaces Y" without usage evidence becomes a choice.
- **Stage 1, found in the code:**
  1. **Architecture:** the probe is the standard list (the kit has no architecture file under principle 0); what neighbouring code already shows is not recommended;
  2. one group per in-house library (is the old version still allowed, which framework controls stay allowed);
  3. **old and new ways:** where two ways of doing one thing live side by side, the counts in all files and in the files added in the last year; the newer way is recommended only when recent files clearly use it, otherwise you choose. A folder with no change for a year is asked, never recommended;
  4. **models to copy:** for a kind of file the repo keeps adding, one recent file that new ones follow, offered only when the newest and oldest files of that kind differ in shape (at most 5 kinds);
  5. **changes that go together** ("when the diff touches X, …": a route table that gains a line with every new file, a key added in every language file, version pins that must match another file, generated files that must not be hand-edited, a migration that needs a rollback): a rule when the author must make the second change, a review-only check when only a look is needed; never a pair a tool already reports, never a restatement of a rule.
- **Stage 2, suggested from the kit:** one group per kit file with Implement items that fit the repo: `coding/review-basics`, `testing/basics`, `security/basics`, `ui/forms-and-actions`.
- **Stage 3, your own, in a loop:** the other probe suggestions plus free text, for conventions when writing code and for what reviewers should check or leave alone, then a question after every answer until you say no. The question is built from the context, never a bare "anything else?": what was just added, what the kept rules cover, up to 3 areas no rule touches yet with their evidence (for example date handling with the library and file count), and one question naming them.
- **Severity and Do not flag are not asked separately:** each item is shown with its severity (kit items keep theirs; the agent proposes one per repo rule and you may change it), and the agent drafts the Do-not-flag list from what the linter, compiler and CI enforce, the kit's lines and repo noise. A kept rule is used while writing code (story-runner, bug-fixer, code-refactor) and checked in review at its severity (pre-pr-check), so nothing is asked twice; `review/finding-quality` is always on.
- **One read-back, then the files are written:** everything is read back for your confirmation, grouped by stage, and written into the topic files of what each item is about. After writing, `scripts/check_standards.py` checks the files (frontmatter and `id` against the path, `applies_to` globs against tracked files, section names, IDs: the topic's letter and a number (`A` architecture, `C` coding, `U` ui, `O` ops…; `V` for a review-only check), unique, every ID a Review line names defined); the agent fixes them until it prints OK.
- **What you add in your own words is confirmed first:** the agent drafts it as it will be written (trigger, where it applies, new code only or existing code too, exceptions, severity), checks it against the code (how many places follow it and how many do not, conflicts, whether a tool or a kept rule already covers it, whether a reviewer can check it at all) and asks "Is this what you mean?": as drafted, narrower, wider, or your correction.
- **Not offered:** a kit item whose trigger a command shows to be absent (a server-side check with no server handler, an injection check with no HTML, URL, WebView, shell or query sink, testing items with no test runner) is not asked; it is listed in one line with the command and count, and you can bring it back through Other. Items whose trigger needs reading code (secrets, personal data, error text) are always asked.
- No question limit: the loop ends when you say no. Headless runs take each Recommended line and end the loop. Redo one stage with `dk:init standards found`, `dk:init standards kit` or `dk:init standards own`.

**Kit standards** (all `experimental` until measured on new bugs): `review/finding-quality` (always on), `coding/review-basics`, `security/basics` (OWASP Top 10:2025, ASVS 5.0), `testing/basics`, `ui/forms-and-actions` (WCAG 2.2).

**`CONSTRAINTS.md` versus standards.** Both are optional parts of your setup, but they answer different questions:

| | Standards (`.dev-kit/standards/`) | `CONSTRAINTS.md` |
|---|---|---|
| Answers | How is code written in this repo? | How good must a change be before it ships? |
| Content | Rules the agent cannot guess, by topic, with IDs (for example "use the in-house controls") | Numbers with the command that checks each (for example "zero type errors: `tsc --noEmit`", "changed lines ≥ 80% covered"), a floor that always applies (no new `@ts-ignore`, stubs, skipped tests, secrets), agreed exceptions |
| Used when | Planning, coding and review | `dk:pre-pr-check` step 1: a change that breaks it is a blocker |
| Purpose | Code that fits the repo | The agent cannot quietly lower the bar to get green |

Without `CONSTRAINTS.md`, `dk:pre-pr-check` still flags new skips, suppressions, deleted asserts and weakened thresholds in the diff. The file adds numeric gates for dimensions the repo does not check yet (coverage, type errors, security scans, performance or accessibility budgets). It costs up to four more questions (which dimensions, block or warn, target numbers or "measure today and hold", slowest acceptable check) and possibly a tool to install, always asked first. Its benefit has not been measured in the dev-kit lab, which is why the default is no. The interview comes from the `constraint-driven-development` part (agent-skills).

**Outputs:** `config.yml`, the `.dev-kit/` directory, the standards you chose, the init report, optionally `.dev-kit/CONSTRAINTS.md` and the graph indexes. Nothing to commit.

---

## 3.2 `dk:bug-fixer`

**Use when:** a bug ticket, including performance bugs (something got slower after a change).

**Steps:**
1. **Reproduce and find the root cause.** For a hard bug or a performance bug, read the `systematic-debugging` or `diagnosing-bugs` part and follow it.
2. **Write a regression test** that fails for the right reason → fix at the root cause → test goes green.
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
3. **Follow rule C1:**
   - **Small work:** do it right in the session, tests first, one commit per behavior, on a feature branch: on the base branch it creates one before the first commit, since an empty `<base>...HEAD` leaves pre-pr-check nothing to review.
   - **Large work** (more than 3 tasks or several modules): use the parts in order: `writing-plans` → `using-git-worktrees` → `subagent-driven-development`, stopping before SDD's own finishing step.
4. **Run `dk:pre-pr-check`.** For large work it runs in the worktree, on the feature branch, before anything is merged; only on GO does `finishing-a-development-branch` offer its options (merge, PR, keep the branch) and you choose; with nobody to answer, the branch is kept.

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
1. **Run the check commands right now** and keep the output as Evidence. An empty diff (on the base branch itself, or already merged) stops the run: nothing to review, no verdict. The review covers HEAD; uncommitted changes are left alone and named in the report; the checks then ran on them, not on HEAD, so the verdict is NO-GO until you commit them, and it asks you before fixing anything while they are there. A check that fails outside the baseline, or cannot run, makes the verdict NO-GO on its own. Read `git diff <base branch>...HEAD` for signs of lowered standards: new tests skipped, `noqa`/`ts-ignore` added, asserts removed, thresholds lowered.
2. **Pick the review level per rule C2:**

   | Level | When | What it does |
   |---|---|---|
   | Self-review | Diff ≤ 2 files and < 50 lines (measured with `git diff --shortstat`) | Read the `code-review` part and apply its two axes yourself; spawn no subagent |
   | 1 reviewer | Everything else | 1 general-purpose subagent that reads the `code-review` part |
   | 4 reviewers | You ask for it, or the diff touches auth/permissions, secrets, personal data, migrations, config/env | In parallel: 2 `code-review` reviewers (one axis each), `dk:security-auditor`, `dk:test-engineer` |

   Each reviewer receives the diff range and the spec/issue text, and returns `file:line | blocker/major/minor | reason`.
3. **Merge the results** into one table on the blocker/major/minor scale. If any blocker is still open, or a check failed, `Verdict: NO-GO`; otherwise `GO`.
4. **If there are blockers:** read the `receiving-code-review` part, fix with evidence (or push back with a reason), commit each fix, and go back to step 1. At most 2 rounds.
5. **Report with the findings table.** On GO and unless in report-only mode, write `.dev-kit/reports/pr-body.md` per the `pr` part (Summary / Evidence / Merge Danger), with Evidence being the output of step 1.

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
1. **Look at what the idea touches** (files, docs, recent commits). An idea that spans several independent subsystems is split; one at a time.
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
1. **Board settings:** a full link is fetched at once; afterwards, if `.dev-kit/config.yml` has no `ticket:` section, it writes one from the link and tells you.
2. **Credentials:** `scripts/ticket.py check`; Jira uses an API token you store with `ticket.py login jira` in your own terminal, Azure DevOps uses `az login` (or a PAT). Images whose link points outside the board are downloaded without the token; internal addresses (localhost, LAN) are not blocked.
3. **Fetch** by link or key, or **query** with JQL / WIQL written from your words. Each ticket keeps what the board shows: the sections in the order of the real form (the Azure DevOps layout is read, since organisations customise it), images where they appear, links (related items, PRs, commits), attachments and comments in the board's order. A Task or Sub-task under a story is written into the story's file, after the story's own content, with a section of its own and the story's children.
4. **Translation** on request (`ticket.<lang>.md`, the original stays the source of truth; a changed ticket marks it stale).
5. **Next skill:** Bug → `dk:bug-fixer`, story → `dk:story-runner` (or `dk:brainstorm` when it is too thin), tech debt → `dk:code-refactor`, otherwise it asks; `ticket.types` overrides. For one ticket it offers to run it with the file as the card.

```mermaid
flowchart LR
    A["Link / key / filter"] --> B["check credentials"] --> C["ticket.py fetch | query"] --> D[".dev-kit/tickets/KEY/ticket.md"] --> E["translate? (optional)"] --> F["next: dk:bug-fixer | story-runner | ..."]
```

