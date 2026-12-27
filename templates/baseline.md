# Known failing tests (baseline)

> Accepted on: <YYYY-MM-DD> · Commit: <sha> · Command: `<test command>`
> Totals: <passed> passed · <failed> failed · <skipped> skipped

These failures existed before dev-kit was set up. A check passes when nothing fails outside this list.
Remove a line when the test is fixed; never add a line to make a change pass. The last section is the one exception: `dk:pre-pr-check` adds a test there only after the base branch failed it too, or when the user accepted it.

## Failing tests
- <test name exactly as the runner prints it>

## Also failing on the base branch
- <test name> — <YYYY-MM-DD>, base <short SHA> (it fails in `.dev-kit/base-test-<short SHA>.log`) or accepted by the user | none
