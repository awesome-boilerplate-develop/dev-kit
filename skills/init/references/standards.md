# Step 6: standards

Read at step 6 and for `dk:init standards`. One pass: probe, draft, one question for the user's own rules, one read-back, write, check.

## Principle 0

Write a rule only for what the agent **cannot learn from the code** at the time it works a card, or has been seen to get wrong (`docs/en/09-init-and-standards.md`). Not naming, style, file placement or a pattern every neighbouring file already shows; not what a linter, the compiler or CI already fails on. When in doubt, leave it out: a rule can be added later with `dk:init standards <a rule in words>`.

## Probe (no questions)

With a code graph (`graph.graphify` true), use it to find your way (rule G1, `${CLAUDE_PLUGIN_ROOT}/rules/graph-playbook.md`): `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/graph.py ready`, then `graph.py map`, and `graph.py importers <file or package>` and `graph.py users <Class.method>` for the topics below. Counts used as evidence come from `git grep`, since the graph misses some uses. Without a graph, use grep and file reads. Look for:

1. **In-house libraries**, in three places: internal-scope packages; unscoped dependencies the team owns (not a known public library: the `repository` or author in its `package.json` is a person's or the company's account); and **folders inside the repo** of wrapper components or base classes over the framework, often behind a `tsconfig` `paths` alias or a barrel file. For each: how many files import it, old and new versions, tag prefixes against framework controls (`mat-*` and similar), which one recent files use, its component or class list (`index.ts`, `public-api.d.ts`, `index.d.ts`). Something imported by many files counts even when it is not a package.
2. **Paths new code must go through:** a wrapper every backend call uses, a permission-key map, a config/environment accessor, a shared base class; only when an agent could plausibly bypass it (the framework's own way also works).
3. **Changes that go together:** run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/history_scan.py` from the repo root (run it, do not read it). It lists files that changed together and files that changed whenever a file was added to a folder (a route table, a registry, every language file). Leave out pairs a tool or a test already fails on.
4. **Rules the project writes down:** read `README.md`, `CONTRIBUTING.md` and every Markdown file under `docs/` in full, not only grep hits. List each sentence, list step or table row that states an obligation: it says must, every, each, always, never, only or required, or it is a numbered step of how to add something. For each, count in the code how many places follow it and how many do not. A followed obligation that a change to one file can miss is a recommended rule, one item per obligation, citing the doc line; a step a tool or a test already fails on goes to Do not flag. Config that turns an automatic step off (so someone must do it by hand) counts as an obligation. An agent changing one file does not read these docs. `CLAUDE.md` and `AGENTS.md` are left out: the harness loads them every session.
5. **What tools enforce:** linter, type checker and CI configs; this becomes the Do-not-flag list.
6. **Kit files** whose `applies_to` matches the repo (`coding/review-basics`, `testing/basics`, `security/basics`, `ui/forms-and-actions`) are kept and ticked by default, every item on. Then look for each item's "When …" trigger with a command; only an item whose trigger a command shows to be absent (no server handler, no HTML/URL/shell/query sink, no test runner) is unticked and goes to `standards.disable` with the command and count. An item you did not check, or whose trigger needs reading code (secrets, personal data, error text), stays on. In a server project (an HTTP framework in the dependencies) the server-side items stay on even before the first route exists: the project will grow them.

## Draft

- One item per finding: ID, trigger ("When X, …"), what it asks, a one-line why with the evidence count, severity, the file it goes to.
- **Severity:** blocker when data is written wrongly or a contract breaks, major when a user sees wrong behaviour, minor otherwise. Kit items keep theirs.
- A second change the author must make (add the route, add the menu entry, add the key in every language file) is a rule with an `## Implement` item; a look-only check is a review-only `V` line. Such a pair is **recommended** when the scan shows it in at least half of the commits that changed the first file and the second file is not next to the first (a menu, a route table, a registry, a language file): an agent working in one folder does not see it. A file the scan shows changing whenever a file is added to a folder (a registry, a plugin list, an index that lists them) is **recommended wherever it lives**, even in the same folder, when that holds for at least half the additions: the new file does not show that it must be registered. A pair the framework's own generator or compiler handles (a component and its module) is not.
- **An in-house library is always a recommended rule** (`U`: new code uses its components, with the component list; Do not flag: existing uses of what it replaces). It is the one kind of rule measured to change what the agent writes; a README or doc saying the same is no reason to leave it out, since the agent does not read them while it works a card. When an older version or framework controls (`mat-*`) are still used, the rule names which one new code uses, following the files added most recently, with the counts.
- Recommend any other item only with evidence for it in this repo. Where two ways coexist and recent files do not clearly pick one, it is an unticked line with both counts; the user ticks it with the way they want.

## The user's own rules (one question)

Its own message, before the read-back, in a run of the whole step (not when `dk:init standards <a rule in words>` already gave the rule). Ask whether the user has rules of their own for this repo, on any subject, not only code: how to commit (author, message form, AI lines), branches and PRs, language, folders not to touch, tests. Give 2 or 3 examples that fit this repo, from what the probe saw; on a re-run, name the own rules already in `.dev-kit/standards/`.
- `A` none now (they can be added later with `dk:init standards <a rule in words>`); Other: the rules in the user's own words, as many as they like in one answer. Ask once, no loop. Headless: `A`.
- **Each rule in the user's words:** draft it as an item (trigger, what it asks, where, severity) and check it against the code: how many places follow it and how many do not; whether a tool, a kept rule or neighbouring code already covers it; how a reviewer can check it (a commit rule is read from `git log`, not from the diff). A rule on who commits covers author and committer: the item gives `git -c user.name=… -c user.email=… commit`, since `--author` alone leaves the committer as in the git config. Show it in the read-back as a ticked line with that evidence, in a group of its own. The user asked for it, so principle 0 does not drop it: say in the line when something already covers it, and let the user decide.

## The read-back (one question)

Its own message, a checklist grouped as your own rules, found in the code, from the kit, Do not flag:
- `☑` will be written, `☐` will not (not recommended, or not offered with its command and count), each with ID, a few words, the evidence and, for repo items, severity and file. Print the file where an ID repeats across files.
- `review/finding-quality` is always on; say so in one line.
- Choices: `A` write as ticked (Recommended); `B` stop without writing; Other: `+ID` / `-ID` (`file#ID` when an ID repeats), a Do-not-flag line named in words, or one more rule in your own words (drafted and checked as above, shown as a new line).
- After any change, show only the changed lines, then ask `A` / `B` / Other again. Write only after `A`; no reply is not a yes. Headless: take `A` and list the ticks as assumptions in the report.

## Write

- Files follow `${CLAUDE_PLUGIN_ROOT}/templates/standard.md`. Repo items → `.dev-kit/standards/<topic>/<name>.md`, `id: <topic>/<name>` matching the path, `scope: project`, `status: experimental`. Kit files kept → `standards.kit` in `config.yml`; unticked kit items → `standards.disable`. Re-runs only add.
- **IDs:** the topic's letter and a number, unique in the file, exactly as shown in the read-back: `A` architecture, `C` coding (date handling included), `T` testing, `S` security, `U` ui (in-house component libraries, translation files), `P` api, `D` data (stored data, schemas, migrations), `O` ops (environment, pipeline, dependency files), `R` process (commits, branches, PRs). A review-only check is one `## Review` line starting with its ID: `- V1 When the diff touches X, check Y → major`. Do-not-flag lines have no ID.
- A rule goes under `## Implement` (or `## Design`) of the topic it is about, with its `## Review` line at its severity.
- From the repo root run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_standards.py` (run it, do not read it). On FAIL lines fix the files and run again, at most 3 times; put its last output in `init-report.md`.
