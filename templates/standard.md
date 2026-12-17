---
id: <topic>/<short-name>          # kebab-case; equals <folder>/<file name>, in team folders too
topic: <architecture|coding|testing|security|ui|api|data|ops|process>   # required; equals the folder
scope: <kit|team|project>
status: experimental              # experimental | validated
applies_to: ["<glob>"]            # files this standard is about
references: <optional: where the rule comes from (doc, package API file, standard)>
---
## Design
<!-- while writing a spec or plan; delete if not used -->
## Implement
- <X1> When <situation>, <do this>. Why: <one sentence>.
## Review
- <X1> on the diff: <what to look for> → <blocker|major|minor>
## Do not flag
- <what reviewers must not report for this topic>
## Severity
- <anchors: what counts as blocker / major / minor here>
