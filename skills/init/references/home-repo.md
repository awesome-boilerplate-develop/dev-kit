# Setting up one repo of a home

Read when `dk:init` sets up a repo and `home.py show` finds a home, or the user agreed to link the repo to the one above it. The link goes both ways: the repo names its home, the home names the repo. The home reads the repo's `.dev-kit/` live, so copy no command, branch or rule into it.

Below, `<home>` is the home's folder and `home.py` means `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/home.py` (run it, do not read it).

## With the question of step 3

1. `home:` in the repo's `.dev-kit/config.yml` is the home's path, absolute or with `~`.
2. The repo is not in `home.yml` → in a question of its own, right after step 3, propose its entry: `path`, `clone`, `owns:` (areas of work separated by commas, at most about 100 characters, unlike every other repo's) and, when the code shows it, `run_with:`. `A`: add it. On yes, first, when the repo lies inside a home that is a git repo and `home.py scan`, run in the home, calls it `not ignored: <line>`, add that line to `<home>/.gitignore` and the same with `!` in front to `<home>/.ignore`, so that a search from the home still looks inside; then add the entry to `home.yml`. Change no other line in these files.

## In place of step 7

The board is the home's; `home.py show` prints it. Never write `ticket:` into the repo unless the user says that this repo uses another board.
- `board: none` → no question: `dk:init home` asked it. The report says that `/dk:init ticket`, run in the home, connects one for all repos.
- A board → no question; name it in the report. The repo has the same one in its own config: leave it, and say in the report that it can go.

## After the report of step 8

1. Add one row to `<home>/.dev-kit/init-report.md` (a home made before 1.29 that has `docs/init-report.md`: that file), in the table under `## Repos set up` at the end of the file. Make the file or that section when it is missing. In English. A repo that has a row already: replace its row.

   ```markdown
   ## Repos set up

   The state on that date; `.dev-kit/` of the repo is what counts now.

   | Date | Repo | dev-kit | Baseline | Report |
   |---|---|---|---|---|
   | 2026-01-31 | web | 1.28.0 | green | `repos/web/.dev-kit/init-report.md` |
   ```

2. Run `home.py check`. Fix a `problem:` about this repo; name the others in the reply.
3. In the reply, name the files changed in the home. They are the user's to commit: never commit there, unless this run is part 7 of `home.md`, whose part 8 does.
