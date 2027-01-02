English | [Tiếng Việt](../vi/05-setup-and-usage.md) | [简体中文](../zh-CN/05-setup-and-usage.md) | [日本語](../ja/05-setup-and-usage.md)

# 5. Setup and usage

## 5.1 Requirements

| Item | Notes |
|---|---|
| Agent CLI | Claude Code is the reference CLI (the lab used 2.1.296). Codex, Copilot CLI, Antigravity (`agy`), OpenCode and omp can load the kit (section 5.2) |
| `git` | Required |
| The repo's check command | `make check`, `npm test`, … `dk:init` detects and records it |
| `gh` | Optional; dev-kit never opens a PR itself |
| Graphify | Optional, needs `uv` or `pipx`. `dk:init` checks with `scripts/graph.py check`; if it is missing it asks, then installs it with that script and builds the code graph by default |

## 5.2 Install

dev-kit follows the Superpowers approach: **one `skills/` set, one manifest per CLI**. What differs between CLIs lives in [`harness/`](../../harness/README.md). Each controller opens with a **Harness** paragraph: on a CLI that does not substitute `${CLAUDE_PLUGIN_ROOT}`, the agent finds the kit directory itself (two levels above `SKILL.md`, after resolving symlinks) and reads the notes for its CLI.

**Claude Code** (reference CLI):

```bash
claude plugin marketplace add awesome-boilerplate-develop/dev-kit
claude plugin install dk@dev-kit
```

Inside a session: `/plugin marketplace add awesome-boilerplate-develop/dev-kit`, then `/plugin install dk@dev-kit`. To try a local checkout without installing (for example while changing the kit): `claude --plugin-dir /path/to/dev-kit`.

Check that it loaded: in a session, ask the agent to list the skills that start with `dk:`. You must see all 7: `dk:init`, `dk:brainstorm`, `dk:ticket`, `dk:story-runner`, `dk:bug-fixer`, `dk:code-refactor`, `dk:pre-pr-check`.

**Other CLIs** (installed from the public repo on 2026-10-14; details and caveats are in each file under `harness/`):

| CLI | Install command | Notes |
|---|---|---|
| Codex 0.160.1 | `codex plugin marketplace add awesome-boilerplate-develop/dev-kit` then `codex plugin add dk@dev-kit` | Codex installs a copy per version ([codex.md](../../harness/codex.md)) |
| Copilot CLI 1.0.89 | `copilot plugin marketplace add awesome-boilerplate-develop/dev-kit` then `copilot plugin install dk@dev-kit` | Installing straight from a repo or path still works but is reported as deprecated ([copilot.md](../../harness/copilot.md)) |
| Antigravity 1.3.5 | `agy plugin install https://github.com/awesome-boilerplate-develop/dev-kit` | `agy` registers both `agents/` and `rules/*.md` ([antigravity.md](../../harness/antigravity.md)) |
| omp 18.10.4 | `omp plugin marketplace add awesome-boilerplate-develop/dev-kit` then `omp plugin install dk@dev-kit` | omp reads Claude Code plugins; the two review agents appear as named task agents ([omp.md](../../harness/omp.md)) |
| OpenCode 1.18.35 | clone the repo, link each `skills/<name>` directory into `~/.config/opencode/skills/` | Allow reading the kit directory with `permission.external_directory` ([opencode.md](../../harness/opencode.md)) |

Not supported:
- **Gemini CLI:** since 2026-06-18 Google has moved free-tier and Google One users to the Antigravity CLI.
- **Cursor (dropped in 1.2.3):** never verified, because `cursor-agent` needs a login.
- **pi (set aside for now):** pi 1.0.2 installs and loads the kit, but core pi has no subagent tool, so every review role would have to run in the main session; that mode has not been measured.

dev-kit's rules and lab evidence were measured on Claude. On the CLIs in the table, loading the kit has been verified; review quality has had only one backtest, on Codex, and the other CLIs are unmeasured ([06](06-evidence.md)).

## 5.3 Install for all projects or per project

| Method | Scope | Notes |
|---|---|---|
| `claude --plugin-dir /path/to/dev-kit` | That session only | Loads a local checkout; touches no configuration; useful while changing the kit |
| `claude plugin install dk@dev-kit` | User (all projects) by default | The install reported `scope: user` (2026-10-14); a project-only option is not verified ❓ |

Suggestion: install for your user, and run `dk:init` only in repos where you use it. Do not enable dev-kit in a repo's shared `.claude/settings.json`: it is a personal kit (rule O1).

## 5.4 Using it with other plugins (Superpowers, code-review…)

**No name collisions:**
- A plugin's skills always carry the plugin name as a prefix (`superpowers:…`, `code-review:…`, `dk:…`).
- dev-kit's sub-skills live in `parts/` and are not registered as skills.

**You do not need to turn other plugins off.** The lab ran 3 cards (B1, S1, P2) with a real global configuration: 17 plugins, including Superpowers and the official `code-review`.
- **Only the `dk:*` skills were invoked;** quality held (3/3, 8/8, 5/5 defects).
- **Cost was about 15–50% higher** than in isolation, because every enabled plugin adds skill descriptions and hooks to the context.

**Good to know:**
- **That test invoked the skill by name** (`Use skill dk:…`). If you only say something general ("fix this bug"), Superpowers may win the skill choice through its `SessionStart` hook (`using-superpowers`). Not measured ❓. Invoking the controller by name is the safe way.
- **To save context,** enable only the plugins you need in that project.

## 5.5 Installing the graph tools with the script

```bash
python3 /path/to/dev-kit/scripts/graph.py check      # is the pinned version installed?
python3 /path/to/dev-kit/scripts/graph.py install    # install it when it is missing
```

| Tool | Pinned version | Installed with |
|---|---|---|
| Graphify (`graphifyy` on PyPI) | 0.9.133 | `uv tool`; falls back to `pipx`. In a folder of its own, `~/.dev-kit/tools/graphify-0.9.133/` (about 120 MB) |

**Notes:**
- **A graphify you already have is left alone** and not used: the kit always calls its own copy.
- **The script registers no MCP server, skill or hook** (it never runs `graphify install`), and passes no API key on, so nothing is sent to an LLM.
- **Upgrading from 1.18 or older:** codegraph and code-review-graph are no longer used. Run `/dk:init` once; where it finds `.codegraph/` or `.code-review-graph/` it installs Graphify, builds the new graph and then deletes the old folders, without asking.
- **`dk:init` calls this script** after asking you. You can also run it yourself.

## 5.6 What if you do not install the graph tools

**Running is not affected:** every controller still does all its steps. Only rule G1 is off:
- the agent finds code with grep and file reads only;
- `pre-pr-check` has no list of changed functions that no test names.

The lab measured 17 SWE Django tasks (Haiku): with and without an index both solved 10/17, at the same cost. The only change was that the agent used grep about half as often. The benefit may be clearer on large or unfamiliar repos, where finding code is the hard part; this is not measured ❓.

## 5.7 First time on a repo

```text
/dk:init
```

On Codex type `$dk:init`; the table below has the command for each CLI. Since 1.14.0 only you can start `dk:init`: the agent cannot start it by itself, so type the command instead of asking for it in words.

The agent probes the repo first, then asks one question at a time, in order: commands and base branch, graph indexes, whether to run the tests now or later (only with 500 or more test files), the baseline (only if it is red), your own rules for this repo (any kind, for example the commit author; "none" is fine), one checklist of standards with the recommended items ticked (what the probe found in your code, what the kit suggests, the Do-not-flag list; you add or remove items), and last, whether you use a kanban board (optional; Azure DevOps or Jira Cloud). Each question shows its evidence and a Recommended answer; reply "default", "skip" or your answer. It creates `.dev-kit/` (ignored by git, nothing to commit). To redo one part later: `dk:init index`, `dk:init baseline`, `dk:init standards`, `dk:init ticket` (connect or change the board); to add one rule: `dk:init standards <the rule in words>`; for the optional quality bar: `dk:init constraints`.

**Starting `dk:init` on each CLI** (dev-kit 1.4.x, runs of 2026-10-15 on one private repo; add "answer in Vietnamese" or your language to the first message if you want):

| CLI | First message | Questions in the interactive session | One prompt per turn (headless) |
|---|---|---|---|
| Claude Code | `/dk:init` (Claude Code has its own `init`) | not run with 1.4.x | `claude -p … --resume <session>`: one question per turn, choices as text (checked) |
| Codex | `$dk:init` | not run with 1.4.x | `codex exec` then `codex exec resume <id> "<answer>"`: one question per turn (checked); `resume` takes `-c sandbox_mode=…`, not `-s` |
| Copilot CLI | `/dk:init` | `ask_user` forms (checked) | `copilot -p` takes every default and asks nothing (checked) |
| Antigravity | `/dk:init`, started with `agy -i` | `ask_question` forms with a "Write-in…" line (checked) | `agy -p` auto-skips the forms and takes every default (checked) |
| OpenCode | `/init …` (skills have no namespace; in `opencode run` this loaded the skill) | not run | `opencode run` then `opencode run -c "<answer>"`: one question per turn (checked); allow the kit folder in `external_directory` first ([opencode.md](../../harness/opencode.md)) |
| omp | `/dk:init` | not run with 1.4.x | `omp -p` then `omp -p -c "<answer>"`: one question per turn (checked) |

For real use, run the interactive session and answer yourself; headless modes are for scripted checks.

## 5.8 Daily use

Call a controller by card type and paste the card in:

```text
Use skill dk:bug-fixer for this card:
<card text / issue link>
```

| Card type | Skill |
|---|---|
| Feature/story | `dk:story-runner` |
| Bug, performance problem | `dk:bug-fixer` |
| Tech debt, refactoring | `dk:code-refactor` |
| Finished branch, check before PR | `dk:pre-pr-check` |
| Check someone else's branch without changing it | `dk:pre-pr-check`, with the phrase "report only, do not change code" |

**For a deeper review than the default:** say explicitly "review with all 4 reviewers" (rule C2).

**Output to look at:**
- `.dev-kit/reports/<name>.md`: what was done, why, the commands run and their results;
- `.dev-kit/reports/<name>.pr-body.md`: the drafted PR body (on GO only);
- `.dev-kit/pr-findings.md`: what scanners and review bots reported on your PRs, noted before each fix; a rule seen on 2 or more PRs is suggested to you as a standard, and nothing is written without your yes;
- `.dev-kit/specs/` (story): especially the **Decisions** section, to see what the agent settled;
- commits on the current branch. dev-kit does not push and does not open a PR.

### Tickets from Jira or Azure DevOps (`dk:ticket`)

Give `dk:ticket` a ticket link (`https://<site>.atlassian.net/browse/PROJ-42`, `https://dev.azure.com/<org>/<project>/_workitems/edit/1234`) or ask for "my open bugs". It writes `.dev-kit/tickets/<group>/<KEY>/ticket.md`, offers a translation, and names the skill to run next, for example `/dk:story-runner .dev-kit/tickets/1100-checkout/1200/ticket.md`. The controllers do not change: the file is the card you hand them.

`dk:init` asks for the board as its last question; `/dk:init ticket` connects or changes it later. If you skipped it, a ticket link still works at once, and for a bare key or a filter `dk:ticket` first connects the board with you.

Sign in once per site or organisation, in your own terminal (the agent never sees the token):

| Board | How |
|---|---|
| Jira Cloud | `python3 <dev-kit>/scripts/ticket.py login jira --site <site>.atlassian.net`: email and an API token from https://id.atlassian.com/manage-profile/security/api-tokens, stored in `~/.dev-kit/credentials.json` (mode 600). Or set `JIRA_EMAIL` and `JIRA_API_TOKEN` |
| Azure DevOps | `az login` (add `--tenant <tenant>` for a work account); the Azure CLI refreshes the token itself. If az is already signed in with an account this organisation rejects, use a PAT (below) instead: another `az login` changes the active account for the whole machine. Without the Azure CLI: `ticket.py login azure --org <org>` with a PAT of scope Work Items (Read) from `https://dev.azure.com/<org>/_usersSettings/tokens`, or `AZURE_DEVOPS_EXT_PAT` |

Two accounts on the same site: `--profile <name>` at login and `ticket.profile: <name>` in the repo's `.dev-kit/config.yml`. `ticket.py check` tells which account a repo uses. It also checks that the project exists.

### Several repos from one home

Work on several repos from one session: open the agent in a **home**, a folder with a `home.yml`, and name the card. A repo on its own needs none of this.

| In the home | What it holds |
|---|---|
| `home.yml` | The repos, what each owns, what runs together (`templates/home.yml`) |
| `AGENTS.md` | Short: "the repos are in home.yml; work with the dk skills" |
| `repos/` | The repos, each with its own git and `.dev-kit/` |
| `.dev-kit/config.yml` | dev-kit version and the board: one for all repos. Tickets are fetched here, and a repo is chosen when a card is implemented. A repo with another board names it in its own config |
| `.dev-kit/init-report.md` | What `dk:init home` found and asked, and the repos set up since |
| `.dev-kit/standards/` | Rules shared by all repos, in the format of `templates/standard.md` |
| `.dev-kit/docs/` | How to run repos together, decisions for the whole system, work that is easy to put in the wrong repo (`which-repo.md`) |
| `.dev-kit/specs/` | Specs that cover several repos |

Older homes have `standards/`, `docs/` and `work/` at the top; they keep working.

**Where the repos lie:** best in `repos/`. The top then holds only the files of the home, and one ignore line covers every repo. When your repos lie directly in the folder, `/dk:init home` recommends moving them there and does it only when you agree; uncommitted work and git worktrees move along. Repos that stay where they are work the same. In a home that is set up already: "move the repos into repos/".

1. In the folder that holds your repos, run `/dk:init home`. It finds the repos in it and one folder further down, asks one question at a time and writes the files above; it overwrites nothing. It also makes the folder a git repo on your machine, with the repos inside it in `.gitignore`, and one first commit of the files it wrote; no remote, no push, a second commit holds what setting up the repos changed there, and later changes are yours to commit. The home's own `.dev-kit/`, tickets included, is part of that git; put `/.dev-kit/tickets/` in `.gitignore` before you add a remote. In a folder that is a git repo already it adds only the missing ignore lines. The files are in English whatever language you chat in, unless you ask for another. Repos that are not there yet: give their git links and it clones them into `repos/`, or beside the repos you have, with the git sign-in you have. In a home that came from git it offers to clone the repos its `home.yml` names. Repos elsewhere: give their paths (`path:` takes a relative path, an absolute one or `~`), and see "Repos outside the home" below. You can also copy `templates/home.yml` and fill it in by hand. Before that first commit it asks for your rules for all repos (commit author, message form, AI lines, PRs); they are kept once in the home's `.dev-kit/standards/`, and the commit follows them.
2. It then offers to set up every repo that has no `.dev-kit/` yet, one after another; stopped halfway, run `/dk:init home` again and it goes on with the rest. It also offers to update repos an older dev-kit set up: missing settings are added, your rules, tickets and known failures stay, and no tests run. For a single repo, also one you add later: "use dk:init for the repo charts". The skills tell you when a repo is new or not set up. Setting a repo up links both ways: `home:` in its `.dev-kit/config.yml` names the home, and the home gets the repo in `home.yml` when it was not there and a row in `.dev-kit/init-report.md`. Commands, base branch, baseline and the rules of that repo alone stay there. When all repos are set up, it offers to move rules that every repo repeats into the home.
3. `python3 <dev-kit>/scripts/home.py check` lists what is missing; `home.py show` lists the repos and their state.
4. In the home: `Use dk:story-runner for <card>, repo charts`. Without a repo name the agent proposes one and asks.

**Repos outside the home:** keep repos inside the home when you can; elsewhere works too, but needs a permission. A CLI works freely only in the folder it was started in, so it asks, or refuses, before it edits a repo elsewhere. Allow those folders once. In Claude Code: `permissions.additionalDirectories` in `.claude/settings.local.json` of the home, a list of absolute paths (`/dk:init home` prints it for you), or `/add-dir <path>` for one session. Absolute paths fit only your machine; in a home you share, use relative ones and add `clone:`.

What happens then:
- **Where the code goes:** a small card gets a branch in the repo's checkout when that is free. A large card, or a checkout with your unfinished work, gets a git worktree in that repo. `worktree: always` in the repo's config asks for a worktree every time.
- **Screens that need several repos** (a shell and its micro-frontends): `run:` names a file that says how to start them, `run_with:` the repos. The UI check opens the screen in the shell and shows that it runs the code of this card.
- **`before_pr:`** commands (a scan, a full build) must pass, or the verdict is NO-GO.
- **A card that touches several repos** is done one repo at a time; the reply names the parts left.

## 5.9 Keeping a trial log

For each card, write one line in a copy of [`templates/dogfood-log.md`](../../templates/dogfood-log.md):
- the path taken (direct or SDD, review depth);
- whether rework was needed;
- what the review really caught;
- cost;
- whether the process got in the way.

At the end of the week, answer the 4 questions at the bottom of the template. This is the main data for deciding the next step, because the lab cannot measure "useful to a real person".

## 5.10 When something goes wrong

| Symptom | Check |
|---|---|
| No `dk:*` skills appear | Is the plugin loaded (`--plugin-dir` or `/plugin`)? Is the path correct? |
| The agent calls `superpowers:…` instead of following the controller | Invoke `dk:<controller>` by name; if it is still pre-empted, turn Superpowers off in that project (5.4) |
| A controller stops midway | Report it with the transcript; rule F1 should have prevented this |
| Four reviewers run on an ordinary diff | Check whether the diff touches auth/secrets/personal data/config/migrations; if not, that is a bug in applying rule C2 |
| The report has no check-command output | The command in `.dev-kit/config.yml` is wrong or missing: run `dk:init` again |
