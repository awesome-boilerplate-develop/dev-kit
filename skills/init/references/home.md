# `dk:init home`: a folder for several repos

Read for `dk:init home` only. It writes the files of a home in the **current folder**: `home.yml`, `AGENTS.md`, `CLAUDE.md`, `.gitignore`, `.ignore` and, like in every repo, a `.dev-kit/` for all the rest; then it makes the folder a local git repo, and sets up the repos one after another (part 7). The home holds only what no single repo can say. Commands, base branch, baseline and a repo's own rules stay in that repo's `.dev-kit/`: never copy them here.

## Contents

1 Look · 2 Ask (and Move the repos, Get missing repos) · 3 Write · 4 Link · 5 Local git · 6 Check and reply · 7 Set up and update the repos · 8 Commit what part 7 changed

Below, `home.py` means `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/home.py` (run it, do not read it). Questions follow "How to ask" in SKILL.md.

**Limits.** Never overwrite a file or change a line that is there. Git in the home only as part 5 says: never add a remote, never push. Clone only as "Get missing repos" says. In a repo parts 1–6 change only its `.dev-kit/config.yml`: write `home:`, and take out `ticket:` after answer 6 (part 4); part 7 works in its `.dev-kit/`. No passwords or tokens in any file.

**Language.** Write every file in English, like the templates, whatever language the chat is in: "answer in Vietnamese" is about your replies. Only a request about the files themselves changes this. Names on screen and the user's own terms stay as they are.

```text
home.yml                    the repos; its place marks the folder as a home
AGENTS.md  CLAUDE.md        a CLI reads them only at the top
.gitignore  .ignore
repos/                      the repos, each with its own git and .dev-kit/
.dev-kit/config.yml         dev-kit version, the board
.dev-kit/init-report.md     what was found, asked and done
.dev-kit/standards/         rules for all repos
.dev-kit/specs/             specs that cover several repos
.dev-kit/docs/              which-repo.md, run-<name>.md, decisions for the whole system
```

A home made before 1.29 has `standards/`, `docs/` and `work/` at the top instead, and `home.yml` names them. It keeps working: leave it so, and move nothing unless the user asks. When they do: `git mv` into the places above, change `standards:` and `run:` in `home.yml` and the paths in `AGENTS.md`, and run `home.py check`.

**Where the repos lie.** Best in `repos/`: the top then holds only the files of the home, one ignore line covers every repo, and a new repo cannot end up in the home's git. Repos directly in the home, or in another folder of it (`apps/`), work the same: recommend `repos/`, and accept a no.

## 1. Look (no questions)

- `git status --porcelain` in the home, when it is a git repo: keep the output for part 8.
- `home.py scan` lists the git repos in this folder and one folder further down (`repos/web`), their state, and where a new repo goes. Do not search the rest of the machine; the user can name repos elsewhere.
- `home.yml: belongs to another tool` → stop and say so. No repos below and none in `home.yml` → question 1 asks for them; no one to answer → stop, write nothing.
- `git: this folder is a repo` with code of its own (a build file, a `src/`): the folder may be an ordinary repo. Say so in question 1 and make "a folder above or beside it" a choice.
- For each repo read the README and the start scripts, no more: what it is, its port, and what it loads from another repo (module federation remotes, proxy settings, an API address, a compose file).
- **A repo may be missing:** the scan prints `missing:` for one that `home.yml` names, and a README, start script or import may point to one that is not here (a remote, a proxied service, a sibling folder). Note the name and the file with its line; never guess its link.
- **A `home.yml` is already here:** keep it as it is. Ask only about repos the scan calls `not in home.yml` or `missing:` and about what `home.py check` reports; add to the file, and create only the files that are missing. Nothing new and check is `OK` → no questions about the home; repos directly in it → one line in the reply says that `repos/` is the better place and that they can ask you to move them (`Move the repos`), nothing more; with `git: none` do part 5 and the reply. Then go to part 7: a repo may still be `not set up`, or set up by an older dev-kit. None is → say that nothing is missing and stop.

## 2. Ask (one per message)

1. **Which repos** belong to the home, and where they lie. Always add that a repo not listed can be given as a **git link**, cloned to the place the scan names, or as a path when it is on this machine already; best is inside this folder, since elsewhere the CLI needs permission.
   - Some lie directly in this folder, and there is no `home.yml` yet → `A` (Recommended): all the scan found, and those moved into `repos/`. `B`: all, left where they are. Say why `repos/` is better, and what a move breaks: an editor, terminal or dev server open on the old path, and scripts that reach a file of this folder by `../`. Run `move_repos.py` without `--go` first (Move the repos) and name a repo it refuses. Work not committed moves along.
   - Else → `A`: all the scan found, where they are.
   - Move a repo only on this answer or when the user asks for it; with no one to answer, leave all where they are.
   - None found: ask for the links or paths, one per line; there is no `A` to recommend.
   - The code points to one that is not here: name it, with the evidence, and ask for its link or path; going on without it is a choice.
   - `missing:` with a link: show each link and where it goes. `A`: clone them. This is the first question, before any other. `missing:` without a link: ask for it.
2. **What each one owns**: a table `Repo | Owns`, a few words each on the work that belongs there, drafted from what you read. The skills use it to pick the repo of a card, so two repos must not read alike. Work that looks like it belongs to one repo but sits in another, or needs both, goes in a second short list below the table, not into the table.
3. **What runs together**: to see a change of this repo on screen, which other repos must run, and in which order to start them, with the file and line that shows it. This goes both ways: a page lists the repos it loads from, and a repo without a page of its own lists the page it is seen in. Show it as a table `Repo | Runs with`, one row per repo. Nothing found → say that, `A`: each runs alone.
4. **What must pass before a PR** in a repo and is not run by its own checks (a scan, a full build). Suggest only a command the repo has, and name where. Nothing found → `A`: none. Such a command blocks the verdict when it fails or cannot run: say so.
5. **Link the repos** that are set up (`home:` in their config; skip the question when none is, or all are linked). `A`: yes, it is git-ignored there. One that points to another home: name it, and leave it unless the user picks it.
6. **The kanban board.** It belongs to the home: tickets are fetched here, and a repo is chosen only when a card is implemented. Skip the question when the home has one.
   - The scan prints `board:` for a repo → `A`: this board for the home, and its `ticket:` section taken out of the repos of this home that name the same one. A repo with another board keeps its own, which wins there; name it.
   - No repo has one → as step 7 of SKILL.md: `A` no, or later; `B` yes. On yes follow `${CLAUDE_PLUGIN_ROOT}/skills/ticket/references/connect.md`; its Azure DevOps address may come from any repo of the home.
7. **The user's rules for all repos**, before the first commit here, which must follow them: how to commit (name and email, message form, AI lines), branches and PRs, language. Name the email `git config user.email` gives in the home and in each repo, and the form of the newest commits. `A`: none now; Other: the rules in their own words. Skip the question when `.dev-kit/standards/` has rules already, or the home was finished before this run.

### Move the repos

After answer `A` with the move, before anything else is written; in a finished home, when the user asks.
1. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/move_repos.py repos <repo> [<repo> ...]`, run in the home (run it, do not read it), shows what would move. With `--go` it moves them, keeps their git worktrees working and compares `git status` with before. Never move a repo by another command.
2. `refused:` → nothing moved: run it again without that repo, and name it with the reason. `CHECK:` or `failed:` → stop and show the user the line.
3. In a finished home, now change the old paths: `path:` in `home.yml`, `.gitignore` and `.ignore` (part 5), `run-<name>.md`, and what else `grep -rn` of the old folder names finds in `AGENTS.md` and `.dev-kit/docs/`; not `tickets/`, `specs/` or what `init-report.md` says about the past. `home:` in the repos stays right. Then `home.py check`, and a section in `init-report.md`. The changes are the user's to commit.
4. The reply names the old and the new path of each repo, and says to open editors and terminals on the new one.

### Get missing repos

Right after answer 1 and the move, before question 2, which needs their code. Clone only a link the user typed, or one of `home.yml` they agreed to; with no one to answer, clone nothing.
- `GIT_TERMINAL_PROMPT=0 GIT_SSH_COMMAND="ssh -o BatchMode=yes" git clone -- '<link>' '<folder>'`, one repo at a time, with a long time limit or in the background. The folder is the `path` in `home.yml`, else `<repo name>` in the folder of the scan's line `new repos go in:` (`./repos/` in an empty home). Something is there already → leave it and ask.
- It uses the sign-in this machine has. Never ask for a password or token. It fails → quote the error, give the command without the two settings in front for the user to run, and go on with the other repos. A repo that did not come goes into `home.yml` only when the user wants it there, and the reply lists it as missing.
- A link with a sign-in in it (`https://user:token@…`): write it nowhere in the home, take the address `home.py scan` prints after the clone, and tell the user that git keeps the token in that repo's `.git/config`.
- Then run `home.py scan` again and look at the new repos as in part 1. A repo that `home.yml` described already is done once it is cloned: ask nothing about its entry and do not change it; name a gap you noticed in the reply.

## 3. Write

- `home.yml` from `${CLAUDE_PLUGIN_ROOT}/templates/home.yml`: its two header lines, `version`, `standards`, and the repos in place of the commented examples. `path` relative for a repo inside this folder, absolute or `~` for one outside. `clone` as the scan prints it. Leave out keys without a value. Put text with `:` or `#` in quotes.
- `owns:` is the table of answer 2: areas of work separated by commas, at most about 100 characters, no file names and no explanations. The second list of answer 2, if there is one, becomes `.dev-kit/docs/which-repo.md`: a table `Work | Repo | Why`, with the file that shows it.
- `.dev-kit/config.yml` from `${CLAUDE_PLUGIN_ROOT}/templates/home-config.yml`, with `kit_version` set to the `version` in `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json`. The board of answer 6 goes in place of its commented `ticket:` block, with every key the repo's section had; no board → keep the block, it shows where the board goes. No `.gitignore` in this `.dev-kit/`.
- One document per set of repos that run together, `.dev-kit/docs/run-<name>.md`, and `run:` in each repo of the set points to it. Write it when none exists: the steps in order, the ports, the address to open, each from a file you read. First line: `Not tried yet, written from the READMEs.` An existing document: point `run:` to it.
- `AGENTS.md` from `${CLAUDE_PLUGIN_ROOT}/templates/home-agents.md`, and `CLAUDE.md` with the one line `@AGENTS.md`. Either one there already → leave it, and put the text to add in the reply.
- `.dev-kit/standards/`, `.dev-kit/specs/` and `.dev-kit/docs/`, each with an empty `.gitkeep` when it would be empty. The rules of answer 7 go into `standards/<topic>/<name>.md`, in the format of `${CLAUDE_PLUGIN_ROOT}/templates/standard.md` with `scope: team`; `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_standards.py .dev-kit/standards --no-files` must pass. Write no others now.

## 4. Link

For each repo of answer 5 set `home:` in its `.dev-kit/config.yml` to this folder, absolute or with `~`. Replace the line when it is there, else add it below `base_branch:`; keep every other line. A repo that is `not set up` gets nothing: `dk:init` writes its link.

The board moved to the home (answer 6): only after the home's `.dev-kit/config.yml` is written, delete the `ticket:` section from the repo's config, and nothing else. Tickets fetched there before stay where they are. Then `ticket.py check` (same folder as `home.py`), run in that repo, must still name the board; a sign-in error is no reason to put it back. A repo without a link to this home keeps its section.

## 5. Local git

The home gets a git repo on this machine, so that changes to its files can be seen and undone. No question; the reply says it. The ignore lines come **before** `git init` and `git add`: a repo below that is not ignored would be added as a broken submodule.

1. `.gitignore`: `/repos/` when the repos lie there and it holds nothing else (another folder of repos: the same with its name); one line `/<folder>/` for each other repo of `home.yml` inside this folder; then `.env`, `.claude/settings.local.json`, `.DS_Store`. The file is there → add only the lines that are missing, at its end. The home's own `.dev-kit/` belongs in this git: do not ignore it, and delete a `.dev-kit/.gitignore` that holds only `*`. The folder is a git repo with a remote → also `/.dev-kit/tickets/`, because tickets may hold customer data.
2. `.ignore`, with the same folders as `!/repos/` or `!/<folder>/`. Search tools such as ripgrep skip what `.gitignore` names, so without this file a search from the home finds nothing in the repos. Their own `.gitignore` still counts. The file is there → add only missing lines.
3. By the `git:` line of the scan:
   - `none` → write `.dev-kit/init-report.md` (part 6) first, then `git init -b main`, and `home.py scan` again: every repo inside must say `git ignores it`. Not so → fix `.gitignore` before going on. Then `git add --` with the files this run wrote, each by name (never `-A` or `.`; `.dev-kit` as a whole), and one commit, `Set up the home with dk:init`. Keep that title, part 8 looks for it; a rule of answer 7 on author, email or AI lines holds for this commit too, one on the form of titles does not. A finished home that had no git: add the files listed as written in its init report and those `home.yml` names.
   - `this folder is a repo` without a commit (`git rev-parse HEAD` fails) and with nothing staged → as `none`, without the `git init`.
   - `this folder is a repo` with commits or staged files → no `git init` and no commit; the changes are the user's to commit.
   - `inside the repo …` → no `git init`: say so, and give the lines for that repo's `.gitignore`.
4. The commit fails (no name or email set, a hook) → leave the files staged, quote the error and give the command. Never set a name or email.

## 6. Check and reply

Run `home.py check` until no `problem:` is left that you can fix, and `git status --porcelain` in every repo: nothing may be new.

Then write `.dev-kit/init-report.md`: the date and dev-kit version, the repos found, cloned and missing, each question with its answer (or `assumed`), the files written and left alone, the commands run with their result, and what is not tried yet. A report already there: add this run as a new section at the top and keep the rest; a run that changed nothing adds nothing.

The reply has:
- the files written, the files left alone (with the text to add), and answers taken as assumptions;
- what git did: the commit, or why there is none; that it is local, and that `/.dev-kit/tickets/` goes into `.gitignore` before anyone adds a remote, because of the tickets; and which email the commit carries;
- when a repo lies outside this folder: that the CLI asks, or refuses, before it works there, and how to allow it once. For Claude Code print this for `.claude/settings.local.json` of the home, with the absolute path of every such repo (a file with settings already: only the entries to add); do not write it, a permission is the user's to give. Another CLI: say that the folders must be allowed in its own settings.
  ```json
  { "permissions": { "additionalDirectories": ["/absolute/path/of/the/repo"] } }
  ```
- how to start: `Use dk:story-runner for <card>, repo <name>`;
- when a repo is `not set up` or `older than` this dev-kit: the question of part 7, as the last thing in the reply.

## 7. Set up and update the repos

The home is ready for cards when every repo has its own `.dev-kit/`: without it a skill knows no test command, no known failures and no rules there. `home.py show` marks the others `not set up`, and those of an older dev-kit that lack a setting `older than <version>`, with what they lack (an old version alone needs no update). Neither → part 8.

Ask once, for all of them, with the two groups apart:
- to set up, in the order you will take (first the repos others load from): each has its own questions, installs its packages and runs its tests and build once;
- to update, with its version: a short run without questions; rules, tickets, specs and known failures stay, and no test runs.

The choices:
- `A` (Recommended): all of them now, the updates first, then the others one after another.
- `B`: later. Give the prompt for each one to set up, `/dk:init for the repo <name>`, and say that `/dk:init home` run again goes on here. No one to answer → `B`.
- Other: only the ones they name.

**Update a repo.** Only its `.dev-kit/` changes, and only so:
1. `config.yml`, edited in place: add the keys of `${CLAUDE_PLUGIN_ROOT}/templates/config.yml` it lacks, each with the template's value and comment, and set `kit_version`. Keep every other line. The template's `ticket:` block is not a missing key: the board is the home's.
2. "From dev-kit 1.18 or older" in step 4 of SKILL.md, when it has those keys.
3. Make `specs/`, `plans/`, `reports/` or `.gitignore` (`*`) when missing.
4. `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/list_standards.py`, run in the repo, must list its rules and no `no file` line. Kit standards it does not enable: name them, do not turn them on.
5. One section at the top of its `init-report.md`: date, from and to version, the lines added. `baseline: not-measured` stays; the closing table says so. Its row in the home gets the new version, as `home-repo.md` says.

**Set up a repo.** For each: "One repo of a home" and steps 1–8 of SKILL.md, in that repo's folder, with its questions, its report and its row in the home. Read `home-repo.md` and `standards.md` once. Finish one before the next begins, so that two test runs never share the machine. In the next repo you may recommend an answer the user gave in the one before (commit rules, a runtime version), but ask it; a rule that is in the home already is neither asked nor written again. A repo that cannot be finished (a sign-in, a service) → write its report with what is missing and go on with the next.

**Rules the repos share.** After the last repo of this run, or when the user asks: compare the items in `.dev-kit/standards/` of all repos that are set up. One that asks the same in every one of them (wait for the same scanner, link the work item) and does not hang on the code of one repo belongs in the home. Found some → one question with a table `Rule | In which repos`; `A` (Recommended): keep them once in the home. No one to answer → leave them and name them. On yes:
1. Write them into `.dev-kit/standards/` of the home as in part 3, each with its review, do-not-flag and severity lines and the evidence of all repos. What only one repo says (a limit, a file) stays there as an item of its own.
2. Only then take the items out of the repos, and delete a file that has none left.
3. In each repo, `list_standards.py` must list the home's file as `team`, and `check_standards.py` must pass in the repo and, as in part 3, for the home.

End with a table `Repo | Base branch | Baseline | Still open`, from `home.py show`, and what the user has to do for the open ones.

## 8. Commit what part 7 changed

So that the home does not end with loose changes. Only when all three hold: the home is a git repo without a remote, its history has the commit `Set up the home with dk:init` (`git log --format=%s`), and nothing is staged. Otherwise the changes are the user's to commit: name them.

`git add --` by name the home's files this run changed after that commit, those in `.dev-kit/standards/` included, `home.yml`, `.gitignore`, `.ignore` and `.dev-kit/config.yml` only when the status kept in part 1 did not list them; `.dev-kit/init-report.md` always, because only `dk:init` writes it. Never `tickets/` or anything the user changed. One commit, `Update the home with dk:init`, by the same rules as the first; nothing changed → none. It fails → as in part 5. The reply names the commit; later changes in the home are the user's to commit.
