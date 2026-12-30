# `dk:init home`: a folder for several repos

Read for `dk:init home` only. It writes the files of a home in the **current folder**: `home.yml`, `AGENTS.md`, `CLAUDE.md`, `standards/`, `docs/`, `work/`. The home holds only what no single repo can say. Commands, base branch, baseline and a repo's own rules stay in that repo's `.dev-kit/`: never copy them here.

Below, `home.py` means `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/home.py` (run it, do not read it). Questions follow "How to ask" in SKILL.md.

**Limits.** Never overwrite a file or change a line that is there. Never commit, push, clone, or run `git init`. In a repo the only thing you may write is `home:` in its `.dev-kit/config.yml` (step 4). No passwords or tokens in any file.

## 1. Look (no questions)

- `home.py scan` lists the git repos directly below and their state. Do not search the rest of the machine; the user can name repos elsewhere.
- `home.yml: belongs to another tool` → stop and say so. No repos below → ask for their paths; no one to answer → stop, write nothing.
- `git: this folder is a repo` with code of its own (a build file, a `src/`): the folder may be an ordinary repo. Say so in question 1 and make "a folder above or beside it" a choice.
- For each repo read the README and the start scripts, no more: what it is, its port, and what it loads from another repo (module federation remotes, proxy settings, an API address, a compose file).
- **A `home.yml` is already here:** keep it as it is. Ask only about repos the scan calls `not in home.yml` and about what `home.py check` reports; add to the file, and create only the files that are missing. Nothing new and check is `OK` → say so, no questions.

## 2. Ask (one per message)

1. **Which repos** belong to the home. `A`: all the scan found. Say in one line that repos are best kept inside this folder, and that one elsewhere works too but the CLI needs permission for its folder. Never move or clone a repo for this.
2. **What each one owns**: a table `Repo | Owns`, a few words each on the work that belongs there, drafted from what you read. The skills use it to pick the repo of a card, so two repos must not read alike.
3. **What runs together**: to see a change of this repo on screen, which other repos must run, and in which order to start them, with the file and line that shows it. This goes both ways: a page lists the repos it loads from, and a repo without a page of its own lists the page it is seen in. Show it as a table `Repo | Runs with`, one row per repo. Nothing found → say that, `A`: each runs alone.
4. **What must pass before a PR** in a repo and is not run by its own checks (a scan, a full build). Suggest only a command the repo has, and name where. Nothing found → `A`: none. Such a command blocks the verdict when it fails or cannot run: say so.
5. **Link the repos** that are set up (`home:` in their config; skip the question when none is, or all are linked). `A`: yes, it is git-ignored there. One that points to another home: name it, and leave it unless the user picks it.

## 3. Write

- `home.yml` from `${CLAUDE_PLUGIN_ROOT}/templates/home.yml`: its two header lines, `version`, `standards`, and the repos in place of the commented examples. `path` relative for a repo inside this folder, absolute or `~` for one outside. `clone` as the scan prints it. Leave out keys without a value. Put text with `:` or `#` in quotes.
- One document per set of repos that run together, `docs/run-<name>.md`, and `run:` in each repo of the set points to it. Write it when none exists: the steps in order, the ports, the address to open, each from a file you read. First line: `Not tried yet, written from the READMEs.` An existing document: point `run:` to it.
- `AGENTS.md` from `${CLAUDE_PLUGIN_ROOT}/templates/home-agents.md`, and `CLAUDE.md` with the one line `@AGENTS.md`. Either one there already → leave it, and put the text to add in the reply.
- `standards/`, `docs/`, `work/`, each with an empty `.gitkeep` when it would be empty. A `standards/` here with files of another kind → use `dk-standards/` and name it in `home.yml`. Write no rules now: `standards/` is for rules the user gives for all repos, in the format of `${CLAUDE_PLUGIN_ROOT}/templates/standard.md`.

## 4. Link

For each repo of answer 5 set `home:` in its `.dev-kit/config.yml` to this folder, absolute or with `~`. Replace the line when it is there, else add it below `base_branch:`; keep every other line. A repo that is `not set up` gets nothing: `dk:init` writes its link.

## 5. Check and reply

Run `home.py check` until no `problem:` is left that you can fix, and `git status --porcelain` in every repo: nothing may be new. The reply has:
- the files written, the files left alone (with the text to add), and answers taken as assumptions;
- the lines for the `.gitignore` of this folder, for each repo the scan calls `not ignored`;
- when a repo lies outside this folder: that the CLI asks, or refuses, before it works there, and how to allow it once. For Claude Code print this for `.claude/settings.local.json` of the home, with the absolute path of every such repo (a file with settings already: only the entries to add); do not write it, a permission is the user's to give. Another CLI: say that the folders must be allowed in its own settings.
  ```json
  { "permissions": { "additionalDirectories": ["/absolute/path/of/the/repo"] } }
  ```
- the repos to set up, one at a time, each with its own questions and test run: `/dk:init for the repo <name>`, from here;
- that the files are the user's to commit, and how to start: `Use dk:story-runner for <card>, repo <name>`.
