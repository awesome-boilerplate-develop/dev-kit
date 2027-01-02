# Working from a home (rule H1)

Read this only when `scripts/home.py` found a home: a folder whose `home.yml` names several repos. The session stays in the home; the code, its tests and commits belong to **one target repo per card**. Below, `home.py` means `python3 <dev-kit root>/scripts/home.py`, run from the home or a repo of it.

## 1. The target repo
- Started inside a repo of the home: that repo is the target. Do not ask.
- Started in the home: take the repo the user names, else the one the card or its spec names. A repo is named when its name stands there as a repo; a card about something a repo `owns` does not name it. Not named → work it out from `owns` (`home.py show`), the home's `.dev-kit/docs/which-repo.md` (older homes: `docs/which-repo.md`) when there is one, and the code, and **ask** the user, with your choice as `A`, before any branch, file or edit. No one can answer (headless run) → **stop**: no branch, no spec, no code, also when the choice looks obvious. The reply says which repo you would take and why, and the prompt to run. This goes before "take the most reasonable option" in the skills.
- The card needs changes in several repos: list the part of each repo and ask which one goes first (no one to answer: the one the others depend on). Do that **one** now; name the parts left, with their repos, in the final reply. A question one repo must settle for another (an API shape, an event name) is settled in the spec before the first of them.
- `home.py repo <name>` prints its path, commands, base branch, checkout state and what runs with it. `not on this machine` → stop and give the user the path and the clone command it prints; do not clone. `not set up` → ask before any branch or edit: `A` (Recommended) set it up now with `dk:init` for that repo, then go on with the card; `B` go on without. On `B`, or with no one to answer, the Commands paragraph of the skill decides.
- `home.py show` prints `new:` for a repo below the home (`repos/web`) that `home.yml` does not have. The card belongs there → treat it as `not set up`. Otherwise do not ask: one line at the end of the reply offers `/dk:init for the repo <name>`. The same line names the other repos that are `not set up`.
- The CLI refuses to read or edit in the target because it lies outside the home: stop, change nothing by another way (no shell command in place of the edit), and tell the user to allow the folder (Claude Code: `permissions.additionalDirectories` in `.claude/settings.local.json` of the home, or `/add-dir <path>` in this session).
- Other repos are for reading. Never edit, commit or switch branches there, and never commit in the home.

## 2. Where to work
Say in one line before the first edit: the target, the folder, and why that folder.
- `git -C <path> fetch origin` first. A new branch starts at `origin/<base_branch>`; when the fetch fails, use what is there and name it under the open questions.
- The card already has a branch: go on where that branch is checked out (`git -C <path> worktree list`). `dk:pre-pr-check` works there too.
- The target's own instructions about worktrees and branches go first (place, names, install command).
- `worktree rule: always` → a worktree for each card. `auto` → small work with `checkout: free` gets a new branch in that checkout; large work, or `checkout: busy`, gets a worktree. Never clean, stash or switch a busy checkout to make it free.
- A worktree: part `using-git-worktrees`, run from the target, with `git worktree add`. **Not the CLI's own worktree tool:** the session stands in the home, so that tool makes a worktree of the home. This rule is the consent that part asks for.
- Work in a worktree ends with its report (and `.pr-body.md`) copied to `.dev-kit/reports/` of the target's main checkout. Leave the worktree in place; the final reply gives its path and `git -C <path> worktree remove <worktree>` for after the merge.

## 3. Commands, prompts and instructions
- "Repo root" in a skill now means the folder of §2. Start every command there (`cd <folder> && …`, or `git -C <folder>`): never rely on where the last command ended.
- Every subagent starts in the home. Its prompt gives the absolute path of the folder and says to run every command there; reviewers get it with the diff range.
- Read the target's `AGENTS.md` / `CLAUDE.md` before the first edit. Its own skills are not loaded in this session: list `.claude/skills/` and `.agents/skills/` of the target and read the `SKILL.md` that fits the step.
- Hooks in the target's `.claude/settings.json` do not run from here. When it has some, tell the user before the first commit what they check, and run that check yourself when it is a plain command. Git hooks do run.

## 4. Tickets, specs and decisions
- The board and the fetched tickets belong to the home (`.dev-kit/config.yml` and `.dev-kit/tickets/` there). A ticket gets its repo when it is implemented (§1); a repo's own `ticket:` section wins only for work started in that repo.
- `dk:brainstorm` in the home writes `.dev-kit/specs/<feature>.md` of the home, with a section `## Repos`: a table `Repo | Its part`, one row per repo the work changes.
- A controller given such a spec writes the target's part to `.dev-kit/specs/<feature>.md` of the target, with the path of the shared spec on the `Card:` line, and works from that.
- A decision for the whole system belongs in the home's `.dev-kit/docs/`; propose it to the user, do not write it on your own.
- Files in the home are the user's to commit; only `dk:init home` commits there, without a remote: once when it makes the folder a git repo, and once at the end of a run that set up or updated repos. Unlike in a repo, the home's own `.dev-kit/` is in that git; with a remote, all but `tickets/`.

## 5. Screens that need several repos
When `home.py repo` prints `run:` or `run_with:`, the UI check (`rules/ui-check.md`) uses the whole set:
1. Read the `run:` file and follow it. Without one, start the `run_with` repos in the order printed, each as its README says, then the target.
2. First look which of the ports are taken. A process this session did not start may be the user's: ask before you stop it; with no one to answer, leave it and write `not run: <port> is in use by …`.
3. **Prove the screen runs the target's code of this card**, not another checkout or a deployed build: the folder the server was started in, or a text or file only this branch has. Write that proof on the UI check line.
4. Edits needed only to run locally, in any of these repos, are never committed; undo them and say so.
5. Stop what you started, and nothing else.

## 6. Before the PR
`before_pr:` lines are commands the user requires. In `dk:pre-pr-check`, after the last fix is committed and before the report is written, run each one once in the folder of §2. Each gets a row in **Commands run**, with the command as `home.yml` has it (`|` written as `/`): `PASS`, `FAIL: …`, or `NOT RUN: <reason>` when a tool or a sign-in is missing. The last two make the verdict NO-GO. A commit after them means running them again. `check_report.py` rejects a report without these rows.
