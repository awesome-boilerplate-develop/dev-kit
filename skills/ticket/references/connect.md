# Connect the repo's kanban board

Read by `dk:init` (step 7, `dk:init ticket`) and by `dk:ticket` when the repo has no board yet. It writes the `ticket:` section of `.dev-kit/config.yml` (for a repo of a home, that of the home: the board is shared) and checks the sign-in. One question per message; skip what is already known.

**Connected** means `ticket:` has `provider` with `site` (jira) or `org` and `project` (azure). `ticket.profile` alone is not connected: keep it and fill in the rest.

**Nobody can answer** (headless run, or the question comes back skipped or empty): write nothing, never guess a board, and report the board as not connected, with any board step 2 found.

## 1. Which kind of board
Ask: Azure DevOps or Jira Cloud. Only these two are supported; for another board say so and write nothing. Skip the question when the user already named one.

## 2. Which board
- **Azure DevOps:** read `git remote get-url origin | sed -E 's#//[^/@]*@#//#'` (the `sed` hides a password in the URL). These forms name an org and a project (decode `%20`):
  - `git@ssh.dev.azure.com:v3/<org>/<project>/<repo>`
  - `https://dev.azure.com/<org>/<project>/_git/<repo>`
  - `https://<org>.visualstudio.com/<project>/_git/<repo>`, sometimes with `DefaultCollection/` before the project

  Offer that org and project for confirmation, with "another board: paste a ticket link" as the other choice. The code may live in a different project from the tickets, so never write it unconfirmed.
- **Jira Cloud, or no such remote:** ask for the link of any one ticket and take the values from it: `https://<site>.atlassian.net/browse/<KEY>` or `https://dev.azure.com/<org>/<project>/_workitems/edit/<id>`.

## 3. Write the settings
Only the `ticket:` section; never touch another key. Missing `.dev-kit/`: create it with a `.gitignore` containing `*` (without that file in a home, a folder with dev-kit's `home.yml`, whose git has no remote).

```yaml
ticket:
  provider: jira                 # jira or azure
  site: <site>.atlassian.net     # jira only
  org: <org>                     # azure only
  project: <project>             # jira: the key prefix; azure: the project in the link
  tenant:                        # azure, optional: the Entra tenant az must be signed in to
  profile:                       # optional: a second account on the same site/org
  ac_field:                      # jira, optional: the custom field that holds acceptance criteria (customfield_…)
  translate:                     # optional: a language (vi, ja…) or off; empty = ask after each fetch
  group:                         # optional: feature (default), sprint or none: the folders under .dev-kit/tickets/
  types: { Bug: bug-fixer }      # optional: ticket type → dk skill, overrides the default next skill
```

Write only the keys whose values you have; the optional ones are the user's to add. When the user changes boards, replace `provider`, `site`, `org` and `project`, drop `tenant`, `profile` and `ac_field` (they belong to the old board) and say so.

## 4. Check the sign-in
From the repo root run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/ticket.py check` (run it, do not read it).
- **`OK … as <name>`:** tell the user which account is used. It proves the sign-in and that the project exists.
- **`error: no project …`:** the sign-in works, the project name does not: ask for a ticket link and write the settings again.
- **Any other `error:`** ask: connect now, or later. Later: put the command from step 5 in the final reply.

## 5. Sign in
The user does this; you guide them in numbered steps, with full links and the exact command (the script's own path, filled in). Sign-ins belong to the machine, never to the repo: no `.env`, no token in `config.yml`. Never ask for a token in the chat, never read `~/.dev-kit/credentials.json`, never print a token.
- **Jira:**
  1. Create an API token at https://id.atlassian.com/manage-profile/security/api-tokens (Create API token, copy it).
  2. In their own terminal, not in this chat, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/ticket.py login jira --site <site>`; it asks for the Jira email and the token (input hidden) and stores them in `~/.dev-kit/credentials.json`.
  3. Say "done" here.

  Environment variables `JIRA_EMAIL` + `JIRA_API_TOKEN` also work.
- **Azure DevOps:** the error of step 4 says which case it is.
  - **`az is not logged in`:** nobody is signed in, so `az login` is the short way: they run it in their terminal (`az login --tenant <tenant>` for a work account; in Claude Code they can type `! az login` here), sign in in the browser and say "done" here.
  - **az is signed in, but this org rejects it** (HTTP 401, 403 or 404, another tenant), or az is not installed: recommend a PAT, which is used for this org only.
    1. Create one with scope Work Items (Read) at `https://dev.azure.com/<org>/_usersSettings/tokens`, signed in to the browser with the account that can open the board.
    2. In their own terminal, not in this chat, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/ticket.py login azure --org <org>`; it asks for the PAT (input hidden).
    3. Say "done" here.

    Offer `az login` only as the second choice, and say what it does: the new account becomes the active one for the whole machine, also for other projects that use az. A 404 can also mean a wrong org name: show the org and let them correct it.

  Environment variable `AZURE_DEVOPS_EXT_PAT` also works.

After "done", run the check once more. If it still fails, show the error and leave it for later; do not retry in a loop.
