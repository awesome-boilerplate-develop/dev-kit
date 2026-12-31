English | [Tiếng Việt](../vi/02-architecture.md)

# 2. Architecture

## 2.1 Directory layout

```text
dev-kit/
├── .claude-plugin/
│   ├── plugin.json         # plugin name "dk", version (Copilot CLI also reads this file)
│   └── marketplace.json    # for installing via /plugin marketplace
├── .codex-plugin/plugin.json        # Codex manifest ("skills": "./skills/")
├── .agents/plugins/marketplace.json # marketplace "dev-kit" for codex plugin marketplace add
├── .antigravity-plugin/plugin.json  # Antigravity (agy) manifest
├── .version-bump.json      # manifests that must share one version (scripts/bump_version.py)
├── skills/                 # 7 registered skills: init, brainstorm, ticket + 4 controllers
│   ├── init/ brainstorm/ ticket/ story-runner/ bug-fixer/ code-refactor/ pre-pr-check/
├── parts/                  # 16 sub-skills copied from upstream: NOT registered as skills
├── agents/                 # review subagent personas: security-auditor, test-engineer
├── harness/                # per-CLI tool notes (Codex, Copilot, agy, OpenCode, omp)
├── rules/RULES.md          # the rule set: status + evidence
├── templates/              # spec.md, report.md, config.yml, baseline.md, standard.md, dogfood-log.md
├── scripts/                # check_*.py, bump_version.py, ticket.py, test_*.py, graph.py, history.py, pr_findings.py
├── UPSTREAM.md  LICENSES/  CHANGELOG.md  README.md  docs/
```

**Many CLIs, one set of skills** (the Superpowers approach): controllers are written in Claude Code vocabulary. The **Harness** paragraph at the top of each controller tells the agent how to find the kit directory when the CLI does not substitute `${CLAUDE_PLUGIN_ROOT}`, then points to `harness/<cli>.md`. That file maps `dk:<skill>`, subagents and the two review agents to the CLI's own tools. Controller content is not split per CLI.

## 2.2 Three layers: controller, part, rule

```mermaid
flowchart LR
    U["You: 'use dk:bug-fixer for this ticket'"] --> C["Controller (skills/)"]
    C -- "reads when a step needs it" --> P["Part (parts/<name>/SKILL.md)"]
    C -- "applies the enabled rules" --> R["rules/RULES.md"]
    C -- "spawns when rule C2 requires" --> A["Reviewer subagent (agents/ or general-purpose)"]
    C --> O["Artifact (.dev-kit/) + commit"]
```

### Controller

- A real skill, with `name` and `description` in the frontmatter. Claude Code loads only the description when a session opens.
- Thin: 40–65 lines per file, made of shared blocks (Harness, Parts, Rules, Commands, Graph, Standards, Output) and 4–6 steps of its own.
- Works directly in the main session by default. It reads a part or spawns a subagent only when a step or a rule asks for it.

### Part

- The `SKILL.md` of the original set, copied as a whole directory (including side files such as scripts and prompt templates), with names and references adjusted to match.
- **Not registered as a skill.** The lab showed that if you register a part and then hide it with `disable-model-invocation`, even the controller cannot call it through the Skill tool. Kept under `parts/`, a part costs no context when a session opens, and the controller reads it by path when needed.
- Path: `../../parts/<name>/SKILL.md`, relative to the controller skill's root directory. Paths inside a part are relative to that part's directory.

### Rule

- Lives in `rules/RULES.md`. Each rule has an ID, a statement, a status (**on**/**off**) and evidence.
- Controllers apply only the **on** rules. Details in [04](04-rules.md).

## 2.3 Part map: who uses which part

| Part | Source | Used by |
|---|---|---|
| `grilling` | Matt | story-runner (ambiguous ticket), brainstorm |
| `domain-modeling` | Matt | story-runner (new terminology), brainstorm |
| `codebase-design` | Matt | code-refactor (unclear boundaries) |
| `code-review` | Matt | pre-pr-check (every review level) |
| `pr` | Matt | pre-pr-check (PR body) |
| `diagnosing-bugs` | Matt | bug-fixer (performance bugs, hard bugs) |
| `systematic-debugging` | Superpowers | bug-fixer (hard bugs) |
| `test-driven-development` | Superpowers | story-runner (every story); referenced by `systematic-debugging` |
| `verification-before-completion` | Superpowers | referenced by `systematic-debugging` |
| `receiving-code-review` | Superpowers | pre-pr-check (fixing blockers) |
| `writing-plans` | Superpowers | story-runner, code-refactor (large work) |
| `using-git-worktrees` | Superpowers | large work; referenced by SDD and writing-plans |
| `subagent-driven-development` | Superpowers | large work |
| `requesting-code-review` | Superpowers | SDD needs the `agents/code-reviewer.md` file in it |
| `finishing-a-development-branch` | Superpowers | large work (merge the branch back, clean up the worktree) |
| `constraint-driven-development` | agent-skills | init (creates `.dev-kit/CONSTRAINTS.md`, optional) |

The persona agents `dk:security-auditor` and `dk:test-engineer` (agent-skills) are used only when pre-pr-check picks the 4-reviewer level.

## 2.4 Artifacts: `.dev-kit/`

`.dev-kit/` belongs to you, not to the team: `dk:init` puts a `.gitignore` containing `*` inside it, so nothing in it is ever committed or pushed, and dev-kit never edits a tracked file (rule O1).

| Path | Written by | Content |
|---|---|---|
| `.dev-kit/config.yml` | `dk:init` | Test/lint/build commands, base branch, tracker, graph tools |
| `.dev-kit/init-report.md` | `dk:init` | What exists, what was created, what is missing, commands run and their results |
| `.dev-kit/baseline.md` | `dk:init` (when the baseline is red and you accept it) | List of tests that already fail; controllers compare against this list (rule B1) |
| `.dev-kit/standards/` | you | Your project standards (rule T1); team standards can live in a shared folder set in `standards.team` |
| `.dev-kit/specs/<feature>.md` | story-runner, brainstorm | Per `templates/spec.md`: goal, rules, interface, acceptance criteria, out of scope, **Decisions** |
| `.dev-kit/tickets/<group>/<KEY>/ticket.md` | ticket | The ticket as the board shows it: header, sections in form order, links, attachments, comments, with `images/` and `attachments/`; a task under a story is written into the story's file. `<group>` is the Feature or Epic above it, or the sprint (`ticket.group`). `ticket.<lang>.md` is an optional translation |
| `.dev-kit/tickets/index-<date>.md` | ticket (filter) | The tickets a JQL/WIQL filter found, one table per group, with the dk skill to run next |
| `.dev-kit/plans/` | story-runner/code-refactor (large work) | Plan per `writing-plans` |
| `.dev-kit/reports/<name>.md` | every controller | Report per `templates/report.md`: what changed, why, tests, commands run, review table, open questions |
| `.dev-kit/sdd/<plan>/` | subagent-driven development (large work) | Ledger, per-task briefs, review packets |
| `.dev-kit/reports/<name>.pr-body.md` | pre-pr-check, on GO | PR body: Summary / Evidence / Merge Danger |
| `.dev-kit/GLOSSARY.md`, `.dev-kit/adr/` | the `domain-modeling` part | New terms and decisions; the project's own `GLOSSARY.md` and `docs/adr/` are read, and changes to them are proposed to you |
| `.dev-kit/CONSTRAINTS.md` | the `constraint-driven-development` part (optional) | Your quality bar; `pre-pr-check` checks the diff against it. A project `CONSTRAINTS.md` at the root is read instead |

**Worktrees:** a new git worktree only contains tracked files, so the `using-git-worktrees` part copies `.dev-kit/` (without `reports/` and `sdd/`) into it, and ignores the worktree folder through `.git/info/exclude`. The copy ages: config and standards are read from the main checkout (`list_standards.py`, `check_report.py`), unless git tracks `.dev-kit/config.yml`.

## 2.5 Configuration: `.dev-kit/config.yml`

Illustrative example (the schema is not final):

```yaml
kit_version: 1.13.0   # set by dk:init; when it is older and settings are missing → controllers note "run /dk:init"
base_branch: main
commands:
  check: make check   # one command that runs every check; controllers prefer it
  test: npm test
  lint: npm run lint
  build: npm run build
graph:
  graphify: false    # true when dk:init built the code graph in .dev-kit/graph/ (rule G1)
ticket:             # written by dk:init (dk:init ticket) or dk:ticket
  provider: jira     # or azure
  site: acme.atlassian.net   # azure: org + project
  types: { Bug: bug-fixer }  # optional: ticket type -> dk skill
```

Source template: `templates/config.yml`. If the file exists, controllers use `commands.check` (or `commands.test` if there is no check) and `base_branch`. If there is no file, or it lacks the value (`dk:ticket` can write one with only `ticket:`), controllers use the default branch (`origin/HEAD`, else a local `main`) and `make check` or the test command the repo has (`package.json`, README); when either cannot be found they stop and ask for `/dk:init` instead of guessing, since a wrong base branch reviews the wrong diff. When the local base branch is behind `origin/<base_branch>` and the work contains the newer commits, controllers compare with `origin/<base_branch>`, so other people's commits stay out of the review. `scripts/list_standards.py` adds a note when `kit_version` is missing or older than the kit.

## 2.6 Graph tools (rule G1, `rules/graph-playbook.md`)

| Command (`scripts/graph.py …`) | What it does | Where controllers use it |
|---|---|---|
| `build` (via `dk:init`), `ready` | Builds or refreshes the Graphify graph in `.dev-kit/graph/`; in a git worktree, builds it when the main checkout has one | Every controller, once per session |
| `users <Class.method>` | Every line that uses a function, class or field: `git grep` finds them, the graph sorts them into confirmed, likely and check; for an Angular directive, component or pipe also the templates that use its selector | Before existing code is changed |
| `map` | The areas of the repo with their main parts and what they depend on, the central parts, the entry points | `brainstorm` and `story-runner`, before they ask or plan |
| `def`, `callees`, `importers`, `outline`, `chain`, … | Questions to the graph | Finding code. bug-fixer traces from symptom to code; code-refactor records the blast radius in the report |
| `review --base <base>` | Changed functions no test names, and the files and templates outside the diff that use a changed function or its class, with line numbers | `pre-pr-check`: once, handed to every reviewer |

- **One script in front of [Graphify](https://github.com/Graphify-Labs/graphify):** it installs a pinned version of its own in `~/.dev-kit/tools/`, passes no API keys on (Graphify would send documents to an LLM), stops Graphify from updating skills in your home folder, and keeps its files out of the repo.
- **CLI only:** no MCP server, no hooks, no instruction files written, so no added baseline context.
- **Playbook:** the commands are detailed in [`rules/graph-playbook.md`](../../rules/graph-playbook.md): §1 update, §2 find code, §3 blast radius, §4 existing tests, §5 refactor, §6 module map, §7 review. The 4 controllers and 8 parts each have one line pointing to the right section.
- **Repo without a graph:** controllers skip this step; `users` still lists text matches.
- **From code to documents:** the graph holds code only. `scripts/history.py <file>` lists the tickets that changed a file, from the commit messages, with their ticket, spec and report in `.dev-kit/`. It needs no graph and no LLM, and is as good as the commit messages: a commit without a ticket number leads nowhere.
- **Measured result:** see [06](06-evidence.md), "Graphify instead of codegraph and code-review-graph". The graph alone misses most callers, so `users` lets grep find and the graph only sorts.

## 2.7 Exchange formats between steps

| Exchange | Shared format |
|---|---|
| Ticket → spec | `templates/spec.md` (has a Decisions section) |
| Spec → plan → SDD | Plan per the `writing-plans` part, stored in `.dev-kit/plans/`; SDD reads the plan and writes its ledger to `.dev-kit/sdd/` |
| Spec → reviewer | The controller passes the path `.dev-kit/specs/…` (or the issue text); the `code-review` part looks for the spec in `.dev-kit/specs/` first |
| Reviewer → controller | Each finding: `file:line | blocker/major/minor | reason` (rule S1). Every reviewer, including the 2 persona agents and the reviewers inside SDD, uses the same scale |
| Controller → reader | `templates/report.md`; PR body per the `pr` part |

## 2.8 Overall flow

```mermaid
flowchart TD
    I["dk:init (once)"] --> CFG[".dev-kit/config.yml + green baseline"]
    CFG --> T{"Ticket type"}
    T -- "Story" --> S["dk:story-runner"]
    T -- "Bug" --> B["dk:bug-fixer"]
    T -- "Tech debt" --> RF["dk:code-refactor"]
    T -- "Branch done, preparing PR" --> PP
    S --> PP["dk:pre-pr-check"]
    B --> PP
    RF --> PP
    PP --> OUT["Verdict GO/NO-GO + report + PR body"]
```
