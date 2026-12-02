# Step 6: standards interview

Read at step 6 (and `dk:init standards [found|kit|own]`), before the probe, in both quick and detailed setup.

## Contents

- [Principle 0](#principle-0)
- [The three stages](#the-three-stages)
- [Probe first, no questions, graph first](#probe-first-no-questions-graph-first)
- [How each question looks](#how-each-question-looks): the list in detail, Recommended, answers, items the user adds
- [Stage 1: found in the code](#stage-1-found-in-the-code)
- [Stage 2: suggested from the kit](#stage-2-suggested-from-the-kit)
- [Stage 3: your own](#stage-3-your-own)
- [Severity and Do not flag](#severity-and-do-not-flag): shown with the items, no question of their own
- [The read-back](#the-read-back)
- [Headless runs](#headless-runs)

## Principle 0

Rules are written only for what the agent **cannot know by itself** or has been seen to get wrong (principle 0, `docs/en/09-init-and-standards.md`). Never ask about naming or style: the agent reads it from neighbouring code, and the linter checks the rest.

## The three stages

Standards are chosen in three stages, in this order. Each item is shown once, in the stage it comes from:

| Stage | Where the items come from | Groups, one question each |
|---|---|---|
| 1. Found in the code | the probe | architecture, each in-house library, old and new ways, models to copy, changes that go together |
| 2. Suggested from the kit | kit files whose `applies_to` matches the repo | one per kit file |
| 3. Your own | the user | one loop |

Then one read-back of everything, and the files are written.

- A kept rule is used while writing code (`## Design`, `## Implement`: `dk:story-runner`, `dk:bug-fixer`, `dk:code-refactor`) and is checked in review at its severity (`## Review`, `## Severity`: `dk:pre-pr-check` and its reviewers), so it is never asked a second time for review. `review/finding-quality` (the finding gate, R1–R7 and the certain/suspect tiers) is always on. Open with one line saying these two things.
- `dk:init standards found`, `kit` or `own` runs that stage only, in detailed mode, then a read-back of what that stage adds. Standards files and `standards.kit` / `standards.disable` entries from earlier runs are kept and only added to. The Do-not-flag list is drafted when all stages run or with `found`.

## Probe first, no questions, graph first

When step 4 built the indexes (`graph.codegraph` / `graph.crg` true), find the structure with the graph before reading files (rule G1, `${CLAUDE_PLUGIN_ROOT}/rules/graph-playbook.md`); grep and file reads are for what the graph cannot answer. A small repo, a quick setup or a headless run is not a reason to skip the graph commands. Run once, in this order:

1. Freshness: `codegraph sync` and `code-review-graph update -q`.
2. **Areas of the code:** `code-review-graph architecture --detail-level minimal`: the communities (name, size) and warnings are the starting list for the architecture group.
3. **Central pieces, by topic:** `codegraph explore "<topic>" --max-files 5` for each of: how the backend is called (HTTP or data access), permission or role checks, configuration and environment values, shared base classes or helpers, personal or medical data.
   - Its "Blast radius" lines give symbols with caller counts (for example "`<permission key map>` — 93 callers"): use those counts as evidence.
   - Follow one symbol with `codegraph callers <symbol>` or `codegraph node <symbol>`; these work on symbols defined in the repo, not on framework classes (`codegraph callers HttpClient` finds nothing).
4. **Then files and grep, only for what the graph does not hold:**
   - what the linter and compiler already enforce (their configs; reviewers must not report it again);
   - in-house libraries: internal-scope packages in `package.json` (old and new versions), how many files import each, template tag prefixes against framework controls (`mat-*` and similar), which one recent files use, and the component list from the package's `public-api.d.ts` / `index.d.ts`;
   - what the repo exposes to others (public API, federated remotes, events) when the graph did not show it.

5. **Then the history, for what the files of today cannot show:** from the repo root run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/history_scan.py` (run the script, do not read it). It prints four lists with their counts:
   - files that changed together in the same commits;
   - files that changed whenever a file was added to a folder (a registry, a route table, an index file);
   - the kinds of file the repo keeps adding (`<folder>/*<suffix>`), each with its newest and oldest file;
   - folders with no change for a year.

   When it prints "History too short", the three groups of stage 1 that use it show only what the files prove, and you say so in one line.

Without indexes, do steps 2–4 with files and grep. In `init-report.md`, list the graph commands you ran and the first line `history_scan.py` printed.

## How each question looks

One **group** per question, in the form `SKILL.md` gives under "How to ask" (heading, evidence, choices, Other), for example "Question 9 — kit: coding". Skip a group with nothing to show.

### The list in detail

- Every item with its ID, what it asks of the code, why, its severity, and where this repo hits it (a count or a file from a command you ran).
- Say for each item whether it applies to this stack (the stack found in step 2: a web front end, a mobile app, a back-end service): a kit file is offered when its `applies_to` matches the repo, whatever the platform, so mark an item that does not fit (a server-side check in a client app) as "does not apply here" with the reason, and name the stack's equivalent of a platform term (`localStorage` is `AsyncStorage` in React Native).
- Mark each kit file `validated` or `experimental`.
- A claim such as "X replaces Y" needs usage evidence (recent files use X, or X is used more than Y); otherwise it becomes a choice (`A: shared/services` / `B: services`).

### Recommended

One line the user can accept as is, one reason per part from the probe.
- Recommend an `experimental` kit file when the probe found the situations its items cover; leave out items the linter or compiler already checks or nothing in the repo triggers (for example an item about server-side checks in a front-end repo); recommend a repo item only when usage shows a clear direction and no fact is still needed from the user; prefer a lint rule when a linter could enforce it.
- "All items" is a choice, not a default: recommend it only when the list above shows repo evidence for every item.
- The line is one decision, never "if I had to pick"; with nothing qualifying, write `Recommended: nothing` and why.
- Before sending, check the line against the text above it: every item the text recommends is in the line, and nothing else.

### Answers

- "default" (`A`) accepts the Recommended line exactly as shown; "skip" takes nothing from the group; "Other" takes items one by one (letters or IDs, `<id>#<item>` to switch off one kit item) or free text.
- Never enable a file or keep an item that was not on the screen.
- Never ask whether an item is for the project or a team: everything kept belongs to this repo.

### Items the user adds

**Confirm every item the user adds in their own words** (a convention, a review check, a Do-not-flag line), in any group or loop, before keeping it. Make it its own question, then continue where you were:
- **How you understood it,** drafted as the item will be written: the trigger ("When X, …"), what it asks, where it applies (folders, kinds of file, new code only or existing code too), exceptions, the severity;
- **How it fits this repo,** from commands you ran: how many places follow it today and how many do not, with one example of each; anything it conflicts with (a kept rule, a framework or library default, a neighbouring pattern such as a second base class); whether a linter, the compiler or a kept rule already covers it (name the config), or whether the agent already sees it in neighbouring code (principle 0); and whether a reviewer can check it at all: `dk:pre-pr-check` sees the diff, the spec and the graph summary, not the PR description, CI results or screenshots, so say so when the item depends on them;
- **The question:** "Is this what you mean?" with choices: `A` yes, as drafted; `B` narrower (a concrete proposal, for example "new master tables only", or a version a reviewer can check from the diff); `C` wider (a concrete proposal); or a correction in their words. When the evidence shows no gap (it matches the code and nothing conflicts), say so in one line, and keep the choices.

Keep the item only after the answer, under the ID shown in the confirmation (never renumber it when writing); on a correction, draft and confirm again.

## Stage 1: found in the code

What the probe found that the agent cannot read from one file. Groups, in order:

1. **Architecture**, from the probe: the kit has no architecture file (principle 0: it depends on the repo), so the probe is the standard list.
   - Present the structure as items to confirm: layers and where new code goes, how data is reached, the module system, exposed contracts, config and environment values, permission keys. Each item is a candidate rule with its evidence.
   - Keep out of Recommended what an agent sees by reading neighbouring code (where an existing kind of file already lives, a pattern every file follows); recommend placement only when two places compete or recent files moved.
2. **In-house libraries**, one group each: draft the rule from the probe (Implement, Review, Do not flag, with the component list) and ask only what the code cannot show: is the old version still allowed in new code, and which framework controls stay allowed (the `Do not flag` exceptions).
3. **Old and new ways:** where two ways of doing the same thing live side by side (two folders for the same kind of file, two libraries, helpers or base classes for the same job), the file count does not say which one new code follows.
   - For each pair, show how many files use each way, and how many of the files added in the last year do (`git log --diff-filter=A --since="1 year ago" --name-only --pretty=format:`, then grep those files).
   - Recommend the newer way only when the recent files clearly use it; otherwise it is a choice (`A`: the first way / `B`: the second / `C`: both stay allowed).
   - A folder the scan lists as unchanged for a year is asked, never recommended: it may be finished, not abandoned. Ask whether new code may copy from it.
   - A kept item is a rule ("New code uses X, not Y", or "Do not copy patterns from `<folder>`; change it only when the card asks") with a Do-not-flag line for the existing uses of Y.
4. **Models to copy:** for a kind of file the repo keeps adding (the scan's third list), one recent file that new ones follow.
   - Read the newest and the oldest file of the kind. Offer a model only when they do the same job in two different ways (base class, structure, how dependencies arrive, how errors are returned). Two files that differ because they are for different things are not an old and a new shape. When every file of the kind looks the same, or the newer shape is only what the framework does by default, any neighbour is a good model and no rule is needed (principle 0).
   - Show the kind, the count, the proposed model with its date, and in one line what the older files do differently. At most 5 kinds, the most added first.
   - A kept item is a rule: "When adding a `<kind>`, follow `<path>`: <the two or three points that differ from the older files>", severity minor unless the difference changes behavior.
5. **Changes that go together:** what else must change, or be checked, when one thing changes. From the scan's first two lists and the probe, as "when the diff touches X, …", for example: a registry or route table that gains a line with every new file, a key added in every language file, a schema with its types, version pins that must match another file, generated or vendored files that must not be hand-edited, a migration that needs a rollback, a changed public contract whose consumers must be told.
   - Leave out a pair the agent sees or a tool reports: a source file with its own test, a manifest with its lock file, anything the compiler, a test or the linter fails on when the second change is missing (name the config).
   - When the author must make the second change, it is a rule (`## Implement`: "When adding a file under `<folder>`, add it to `<file>`") with its Review line; when only a look is needed, it is a review-only check (`V`).
   - Leave out any check that restates a rule kept above or a kit item that stage 2 will offer (an environment value in every file, a translation key in every language): that rule is already checked.
   - Show each with its count from the scan ("in 9 of the 11 commits that added a file under `<folder>`") or the path.

## Stage 2: suggested from the kit

**One group per kit file** with `## Design` or `## Implement` items whose `applies_to` matches the repo: `coding/review-basics`, `testing/basics`, `security/basics`, `ui/forms-and-actions`. Show the items of those sections only.
- **Not offered when the trigger is absent:** before listing a file's items, look for each item's trigger (its "When …" condition) in the repo with a command (graph or grep), for example server handlers for a server-side check, HTML, URL or WebView sinks and shell or query calls for an injection check, a test runner for the testing items.
- An item whose trigger a command shows to be absent is not a row and not part of Recommended: list it in one line under the table, "Not offered, no trigger in this repo: S1 (no server handler: `<command>`, 0 files), …", and it goes to `standards.disable` if the file is kept.
- Keep an item as a row when its trigger needs reading code (what an error message shows, what is stored where, whether a secret ships) or the command is not conclusive: a grep finding nothing is not proof there.
- The user brings a not-offered item back through Other. A kit file with no offered item is skipped with that one line.

## Stage 3: your own

**Your own conventions and checks (loop):** list the other repo suggestions the probe supports, each with its evidence, as choices, plus free text. Ask again after every answer, "default" included (it takes the Recommended line), until "no" or "skip". Never ask a bare "anything else?"; build each loop question from the context, in the user's language:
- one line on what was just added (or "nothing added");
- what the kept rules and checks cover so far, by area, in a few words;
- at most 3 new areas of this repo, or kinds of change, that nothing kept touches yet, each with its evidence from the probe (a folder, a dependency, a flow with its file count, "changes under `<folder>`, N files; to the pipeline files"); areas offered before are listed by letter only;
- **one question sentence** that names those areas, for example: "Rules so far cover permission keys, environment values and translations; nothing yet on date handling (`<date library>` in N files) or the report screens (N files under `<folder>`). Is there a convention there, or anywhere else, the agent should follow when writing code, or something a reviewer should check or leave alone?";
- how to end ("no"). Any claim that a linter or the compiler already covers something names the config that shows it.

When the probe has no uncovered area left, say so and ask once whether the team has a convention the code does not show.

Each answer in the user's own words is confirmed as in "Items the user adds", which also settles what it is: a rule for writing code, a review-only check, or a Do-not-flag line. The confirmation does not end the loop: after it, ask the loop question again.

## Severity and Do not flag

Neither is a question of its own: draft them, show them, and let the user change them.

- **Severity:** show each item with its severity where it is first listed. Kit items show theirs; propose one for each repo rule and check from the probe: blocker when data is written wrongly or a contract breaks, major when a user sees wrong behavior, minor otherwise. The user may change a repo item's severity in that group's answer or in the read-back; a kit item's severity changes only through a project rule that overrides it (`docs/en/09-init-and-standards.md` 9.3).
- **Do not flag:** draft the list from what the linter, compiler and CI already enforce (from the probe), the `## Do not flag` lines of the kit files kept, and repo patterns that would only be noise (for example a legacy folder the team does not touch). The exceptions of an in-house library are asked in its group (stage 1); the whole list is shown in the read-back, where the user adds or removes lines.

## The read-back

After stage 3, read everything back as its own question; write only after the user confirms.

- It is its own message and shows what will be written, grouped by stage: every drafted repo rule and check in full (ID, trigger, what it asks, severity, file), the kit files kept and the items switched off, the user's own items, then the Do-not-flag lines with the file each goes to. Never "as above" without the list.
- Its choices: `A` write as shown (Recommended), `B` change something (the user says what), `C` stop without writing, Other. Nothing else is asked in it (not `CONSTRAINTS.md`).
- On a change, confirm an item the user adds as in "Items the user adds", then send the read-back again with the change.
- Wait for the answer and write only after a yes. Never decide an answer for the user: no reply is not a "no".

## Headless runs

In a headless run, take each Recommended line, end the loop at once, and list the choices as assumptions in the report.
