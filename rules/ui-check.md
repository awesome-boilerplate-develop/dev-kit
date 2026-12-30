# UI check: use the changed screen before the review

For a branch that changes something a user sees. Tests that call component methods, and `element.click()` in JavaScript, pass on a control the user cannot reach: one hidden under another layer, cut off, or that only opens on hover.

**In a home of several repos** (rule H1), when `home.py repo` prints `run:` or `run_with:`, follow `rules/home.md` §5 for steps 1 and 2: a screen that needs a host app is opened in it, so a missing host is no reason for `not run`.

1. **Set the app up as its README says** before you start it. A fresh clone or git worktree has no ignored files: a missing `.env` (copy the main checkout's, else the example file; never overwrite one, never commit it) often shows as a blank page or a crash after sign-in. Sign in through the form, with the demo account when there is one, not by writing tokens into storage.
2. **Open it** in the running app, or in the demo page or Storybook the repo already has. Use the browser tool this session has, else the Playwright or Cypress of the repo, else headless Chrome driven by a script outside the repo. Add no dependency, route or demo page for this unless the user agrees. Stop the server and the browser you started.
3. **Do each action of the acceptance criteria** the way a user does: move the pointer to coordinates, then press (Playwright `mouse`, DevTools `Input.dispatchMouseEvent`), type with the keyboard, Tab and Escape where a popup or form is involved. Also one refused action (a missing permission, an invalid value). When an action opens or closes something that lies over the page (a dialog, menu or popup), leave the pointer where it is and look again: what lies under it now gets the hover and the next click.
4. **Look at a screenshot** of every changed screen: cut text, overlap, missing styling or untranslated keys, against the design in the ticket when there is one. Also read the browser console for errors.
5. **A defect** is a behaviour with no test: write the failing test first, fix, commit, and do the action again. Pure styling needs no test.
6. **Write the UI check line** of the report: how it was opened, the actions, what happened, what was fixed. Keep screenshots under `.dev-kit/`.

**It cannot be opened** (needs a host app, a sign-in or a service you do not have; no browser): write `not run: <reason>`, with what you tried, and repeat it under the open questions as something the user must try. A crash or a blank page is not a reason yet, also when the base branch shows it: read the dev server's log and the browser console, and go through the README's setup steps first. Never report an action you did not do.
