# Report: <card title>

> Controller: dk:<story-runner|bug-fixer|code-refactor|pre-pr-check> · Date: <YYYY-MM-DD> · Branch: <branch> · Commits: <short SHAs>

## What changed and why
<2–5 lines; for bugs: the root cause>

## Tests
- Added: <test names>
- Red before the fix / green after (bug fixes): <yes/no + how checked; the red run on the old code goes here, not under Commands run>
- UI check: <how it was opened; each action done with the mouse or keyboard and what happened> | not run: <reason> | no screen changed
- Shared code (dk:story-runner): <reused: names; own: name — what was searched for, what was found and why it does not fit> | nothing of that kind was needed

### Test first (dk:story-runner; other controllers delete this section)
| Behaviour | Test | Red: what failed before the code | Commit |
|---|---|---|---|
| <one rule from the acceptance criteria> | <file › test name> | <the failed assertion, quoted: expected …, received …> | <short SHA> |
- Without a test first: <files — reason> | none

### Reproduction (dk:bug-fixer; other controllers delete this section)
- Reproduced: in the real thing | with a model of <what cannot run here> (the repo's own code run here is the real thing; a simulated device, input method or service is a model)
| How it may behave | Source | Test | Before the fix | After the fix |
|---|---|---|---|---|
| <one way the real thing may behave; only with a model> | <docs, ticket, code, commit, or "guess"> | <file › test name> | works / fails: <what went wrong> | works / not covered: <reason> |
- Only one way: <why no other behaviour is possible> | no

## Commands run
| Command | Result |
|---|---|
| <check command, run on HEAD> | <PASS / FAIL: … / NOT RUN: …, counts; a failure listed in the baseline is PASS> |

## Review setup (required)
- Diff: <merge-base sha>...<HEAD sha> (the range reviewed)
- Last review: <HEAD sha the last reviewer read> — fixes after it: none | <SHAs, minor findings only>
- Tree: clean | uncommitted: <files> (the checks ran with them, not on HEAD: verdict NO-GO)
- Depth: <self | one | four> — reason: <the C2 trigger or "small diff: N files, M lines">
- Graph: <first line of `graph.py review`, as printed: "graph review: N changed functions in N files, N not named by any test"> | "graph review failed: <error>" | "no code graph"
- Standards applied: <ids, e.g. review/finding-quality> | none

## Review
Verdict: GO | NO-GO (from open **certain** blockers, checks that FAIL or did NOT RUN, and uncommitted changes)
- Criteria: <all met, N of N | not met: the criterion, quoted, and its finding | not checked: which and why | none: the card and spec have no criteria> (acceptance criteria of the card or spec; a part left out names who agreed)

### Certain findings
| Severity | Conf. | file:line | Finding (what, when it happens, impact, fix) | Rule | Status |
|---|---|---|---|---|---|
| blocker / major / minor | 80–100 | | | <rule id or —> | fixed <short SHA> / open / pushed back |

### Suspect findings (do not block)
| Severity | Conf. | file:line | Finding | Rule |
|---|---|---|---|---|

## Open questions and assumptions
- <anything the user should confirm; suspected bugs left as-is>
