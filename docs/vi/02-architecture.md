<!-- i18n: source=docs/en/02-architecture.md source_commit=v1.36.0 review=human -->
[English](../en/02-architecture.md) | Tiếng Việt

> Bản dịch này có thể chậm hơn bản tiếng Anh; bản tiếng Anh là bản chính thức. Xem [bản tiếng Anh](../en/02-architecture.md).

# 2. Kiến trúc

## 2.1 Cấu trúc thư mục

```text
dev-kit/
├── .claude-plugin/
│   ├── plugin.json         # plugin name "dk", version (Copilot CLI also reads this file)
│   └── marketplace.json    # for installing via /plugin marketplace
├── .codex-plugin/plugin.json        # Codex manifest ("skills": "./skills/")
├── .agents/plugins/marketplace.json # marketplace "dev-kit" for codex plugin marketplace add
├── .antigravity-plugin/plugin.json  # Antigravity (agy) manifest
├── .version-bump.json      # manifests that must share one version (scripts/bump_version.py)
├── skills/                 # 7 registered skills: init, brainstorm, ticket + 4 controllers
│   ├── init/ brainstorm/ ticket/ story-runner/ bug-fixer/ code-refactor/ pre-pr-check/
├── parts/                  # 16 sub-skills copied from upstream: NOT registered as skills
├── agents/                 # review subagent personas: security-auditor, test-engineer
├── harness/                # per-CLI tool notes (Codex, Copilot, agy, OpenCode, omp)
├── rules/RULES.md          # the rule set: status + evidence
├── templates/              # spec.md, report.md, config.yml, baseline.md, standard.md, dogfood-log.md
├── scripts/                # check_*.py, bump_version.py, ticket.py, test_*.py, graph.py, history.py, pr_findings.py
├── UPSTREAM.md  LICENSES/  CHANGELOG.md  README.md  docs/
```

**Nhiều CLI, một bộ skill** (theo cách của Superpowers): controller viết bằng từ vựng của Claude Code. Đoạn **Harness** ở đầu mỗi controller chỉ cách tìm thư mục kit khi CLI không thay `${CLAUDE_PLUGIN_ROOT}`, rồi trỏ tới `harness/<cli>.md`. File đó ánh xạ `dk:<skill>`, subagent và hai agent review sang công cụ của CLI. Nội dung controller không tách theo CLI.

## 2.2 Ba lớp: controller, part, rule

```mermaid
flowchart LR
    U["You: 'use dk:bug-fixer for this ticket'"] --> C["Controller (skills/)"]
    C -- "reads when a step needs it" --> P["Part (parts/<name>/SKILL.md)"]
    C -- "applies the enabled rules" --> R["rules/RULES.md"]
    C -- "spawns when rule C2 requires" --> A["Reviewer subagent (agents/ or general-purpose)"]
    C --> O["Artifact (.dev-kit/) + commit"]
```

### Controller

- Là skill thật, có `name` và `description` trong frontmatter. Claude Code chỉ nạp phần description lúc mở phiên.
- Mỏng: mỗi file 40–65 dòng, gồm các khối chung (Harness, Parts, Rules, Commands, Graph, Standards, Output) và 4–6 bước riêng.
- Mặc định làm thẳng trong phiên chính. Chỉ đọc part hoặc spawn subagent khi một bước hay một rule yêu cầu.

### Part

- Là `SKILL.md` của bộ gốc, copy nguyên thư mục (kèm file phụ như script, prompt mẫu), sửa tên và tham chiếu cho khớp.
- **Không đăng ký làm skill.** Lab cho thấy nếu đăng ký rồi ẩn bằng `disable-model-invocation`, thì chính controller cũng không gọi được qua Skill tool. Đặt ở `parts/` thì part không tốn context lúc mở phiên, và controller đọc bằng đường dẫn khi cần.
- Đường dẫn: `../../parts/<name>/SKILL.md`, tính từ thư mục gốc của skill controller. Đường dẫn bên trong một part tính từ thư mục của part đó.

### Rule

- Nằm trong `rules/RULES.md`. Mỗi rule có ID, nội dung, trạng thái (**on**/**off**) và bằng chứng.
- Controller chỉ áp các rule **on**. Chi tiết ở [04](04-rules.md).

## 2.3 Bản đồ part: ai dùng part nào

| Part | Nguồn | Được dùng bởi |
|---|---|---|
| `grilling` | Matt | story-runner (ticket mơ hồ), brainstorm |
| `domain-modeling` | Matt | story-runner (có thuật ngữ mới), brainstorm |
| `codebase-design` | Matt | code-refactor (ranh giới chưa rõ) |
| `code-review` | Matt | pre-pr-check (mọi mức review) |
| `pr` | Matt | pre-pr-check (nội dung PR) |
| `diagnosing-bugs` | Matt | bug-fixer (lỗi hiệu năng, bug khó) |
| `systematic-debugging` | Superpowers | bug-fixer (bug khó) |
| `test-driven-development` | Superpowers | story-runner (mọi story); được `systematic-debugging` trỏ tới |
| `verification-before-completion` | Superpowers | được `systematic-debugging` trỏ tới |
| `receiving-code-review` | Superpowers | pre-pr-check (sửa blocker) |
| `writing-plans` | Superpowers | story-runner, code-refactor (việc lớn) |
| `using-git-worktrees` | Superpowers | việc lớn; SDD và writing-plans trỏ tới |
| `subagent-driven-development` | Superpowers | việc lớn |
| `requesting-code-review` | Superpowers | SDD cần file `agents/code-reviewer.md` trong này |
| `finishing-a-development-branch` | Superpowers | việc lớn (merge lại nhánh, dọn worktree) |
| `constraint-driven-development` | agent-skills | init (tạo `.dev-kit/CONSTRAINTS.md`, tùy chọn) |

Các agent persona `dk:security-auditor` và `dk:test-engineer` (agent-skills) chỉ được dùng khi pre-pr-check chọn mức 4 reviewer.

## 2.4 Artifact: `.dev-kit/`

`.dev-kit/` thuộc về bạn, không thuộc về team: `dk:init` đặt bên trong nó một `.gitignore` chứa `*`, nên không thứ gì trong đó bị commit hay push, và dev-kit không bao giờ sửa file đang được git theo dõi (rule O1).

| Đường dẫn | Ai ghi | Nội dung |
|---|---|---|
| `.dev-kit/config.yml` | `dk:init` | Lệnh test/lint/build, nhánh gốc, tracker, công cụ đồ thị |
| `.dev-kit/init-report.md` | `dk:init` | Đã có gì, đã tạo gì, còn thiếu gì, lệnh đã chạy và kết quả |
| `.dev-kit/baseline.md` | `dk:init` (khi baseline đỏ và bạn chấp nhận) | Danh sách test đang fail từ trước; controller so với danh sách này (rule B1) |
| `.dev-kit/standards/` | bạn | Tiêu chuẩn project của bạn (rule T1); tiêu chuẩn team có thể nằm trong một thư mục chia sẻ đặt qua `standards.team` |
| `.dev-kit/specs/<feature>.md` | story-runner, brainstorm | Theo `templates/spec.md`: mục tiêu, quy tắc, giao diện, tiêu chí chấp nhận, ngoài phạm vi, **Decisions** |
| `.dev-kit/tickets/<group>/<KEY>/ticket.md` | ticket | Ticket đúng như board hiển thị: phần đầu, các mục theo thứ tự của form, link, file đính kèm, comment, cùng `images/` và `attachments/`; task nằm dưới một story được ghi vào file của story. `<group>` là Feature hoặc Epic phía trên ticket, hoặc sprint (`ticket.group`). `ticket.<lang>.md` là bản dịch tùy chọn |
| `.dev-kit/tickets/index-<date>.md` | ticket (bộ lọc) | Các ticket mà bộ lọc JQL/WIQL tìm được, mỗi nhóm một bảng, kèm skill dk nên chạy tiếp |
| `.dev-kit/plans/` | story-runner/code-refactor (việc lớn) | Plan theo `writing-plans` |
| `.dev-kit/reports/<name>.md` | mọi controller | Báo cáo theo `templates/report.md`: đổi gì, vì sao, test, lệnh đã chạy, bảng review, câu hỏi mở |
| `.dev-kit/sdd/<plan>/` | subagent-driven development (việc lớn) | Ledger, brief từng task, gói review |
| `.dev-kit/reports/<name>.pr-body.md` | pre-pr-check, khi GO | Nội dung PR: Summary / Evidence / Merge Danger |
| `.dev-kit/GLOSSARY.md`, `.dev-kit/adr/` | part `domain-modeling` | Thuật ngữ và quyết định mới; `GLOSSARY.md` và `docs/adr/` của chính project được đọc, và mọi thay đổi với chúng được đề xuất cho bạn |
| `.dev-kit/CONSTRAINTS.md` | part `constraint-driven-development` (tùy chọn) | Chuẩn chất lượng của bạn; `pre-pr-check` đối chiếu diff với nó. Nếu có `CONSTRAINTS.md` của project ở gốc repo thì đọc file đó thay vào |

**Worktrees:** một git worktree mới chỉ chứa các file được git theo dõi, nên part `using-git-worktrees` chép `.dev-kit/` (trừ `reports/` và `sdd/`) vào đó, và bỏ qua thư mục worktree thông qua `.git/info/exclude`. Bản chép sẽ cũ dần: config và tiêu chuẩn được đọc từ checkout chính (`list_standards.py`, `check_report.py`), trừ khi git theo dõi `.dev-kit/config.yml`.

## 2.5 Cấu hình: `.dev-kit/config.yml`

Ví dụ minh họa (schema chưa chốt cứng):

```yaml
kit_version: 1.13.0   # set by dk:init; when it is older and settings are missing → controllers note "run /dk:init"
base_branch: main
commands:
  check: make check   # one command that runs every check; controllers prefer it
  test: npm test
  lint: npm run lint
  build: npm run build
graph:
  graphify: false    # true when dk:init built the code graph in .dev-kit/graph/ (rule G1)
ticket:             # written by dk:init (dk:init ticket) or dk:ticket
  provider: jira     # or azure
  site: acme.atlassian.net   # azure: org + project
  types: { Bug: bug-fixer }  # optional: ticket type -> dk skill
```

Mẫu gốc: `templates/config.yml`. Nếu file tồn tại, controller dùng `commands.check` (không có thì `commands.test`) và `base_branch`. Nếu không có file, hoặc file thiếu giá trị đó (`dk:ticket` có thể ghi một file chỉ có `ticket:`), controller dùng nhánh mặc định (`origin/HEAD`, không có thì nhánh `main` local) và `make check` hoặc lệnh test repo có (`package.json`, README); khi không tìm được một trong hai thì dừng lại và bảo chạy `/dk:init` thay vì đoán, vì base branch sai sẽ review nhầm diff. Khi base branch trên máy chậm hơn `origin/<base_branch>` mà nhánh đang làm đã có các commit mới hơn đó, controller so với `origin/<base_branch>`, để commit của người khác không lẫn vào phần review. `scripts/list_standards.py` thêm một dòng nhắc khi `kit_version` thiếu hoặc cũ hơn kit.

## 2.6 Công cụ đồ thị (rule G1, `rules/graph-playbook.md`)

| Lệnh (`scripts/graph.py …`) | Làm gì | Controller dùng ở đâu |
|---|---|---|
| `build` (qua `dk:init`), `ready` | Dựng hoặc cập nhật graph của Graphify trong `.dev-kit/graph/`; trong git worktree thì dựng khi checkout chính đã có | Mọi controller, một lần mỗi phiên |
| `users <Class.method>` | Mọi dòng dùng một hàm, class hoặc field: `git grep` tìm, graph xếp thành chắc chắn (confirmed), có khả năng (likely) và cần xem (check); với directive, component hoặc pipe của Angular thì thêm các template dùng selector của nó | Trước khi sửa code có sẵn |
| `map` | Các khu vực của repo, thành phần chính và chúng phụ thuộc vào đâu; các phần trung tâm; các điểm vào | `brainstorm` và `story-runner`, trước khi hỏi hoặc lập kế hoạch |
| `def`, `callees`, `importers`, `outline`, `chain`, … | Hỏi graph | Tìm code. bug-fixer lần từ triệu chứng tới code; code-refactor ghi blast radius vào báo cáo |
| `review --base <base>` | Các hàm đã đổi mà chưa test nào nhắc tên, và các file, template ngoài diff đang dùng hàm đã đổi hoặc class của nó, kèm số dòng | `pre-pr-check`: chạy một lần, đưa cho mọi reviewer |

- **Một script đứng trước [Graphify](https://github.com/Graphify-Labs/graphify):** script tự cài một version ghim riêng vào `~/.dev-kit/tools/`, không truyền API key (có key thì Graphify gửi tài liệu cho LLM), không cho Graphify tự cập nhật skill trong thư mục home, và giữ các file của nó ngoài repo.
- **Chỉ dùng CLI:** không bật MCP server, không cài hook, không ghi file chỉ dẫn, nên không tăng context nền.
- **Playbook:** chi tiết từng lệnh nằm trong [`rules/graph-playbook.md`](../../rules/graph-playbook.md), gồm §1 cập nhật, §2 tìm code, §3 blast radius, §4 test đang có, §5 refactor, §6 sơ đồ module, §7 review. 4 controller và 8 part có một dòng trỏ tới đúng mục.
- **Repo không có graph:** controller bỏ qua bước này; `users` vẫn liệt kê các dòng khớp chữ.
- **Từ code tới tài liệu:** graph chỉ chứa code. `scripts/history.py <file>` liệt kê các thẻ từng sửa file đó, lấy từ commit message, kèm thẻ, spec và báo cáo trong `.dev-kit/`. Lệnh này không cần graph hay LLM, và chỉ tốt bằng commit message: commit không ghi số thẻ thì không dẫn tới đâu.
- **Kết quả đo:** xem [06](06-evidence.md), mục "Graphify thay codegraph và code-review-graph". Riêng graph bỏ sót phần lớn chỗ gọi, nên `users` để grep tìm, còn graph chỉ xếp loại.

## 2.7 Định dạng trao đổi giữa các bước

| Trao đổi | Định dạng chung |
|---|---|
| Ticket → spec | `templates/spec.md` (có mục Decisions) |
| Spec → plan → SDD | Plan theo part `writing-plans`, nằm ở `.dev-kit/plans/`; SDD đọc plan và ghi ledger vào `.dev-kit/sdd/` |
| Spec → reviewer | Controller đưa đường dẫn `.dev-kit/specs/…` (hoặc nội dung issue); part `code-review` tìm spec ở `.dev-kit/specs/` trước |
| Reviewer → controller | Mỗi finding: `file:line | blocker/major/minor | reason` (rule S1). Mọi reviewer, kể cả 2 agent persona và reviewer trong SDD, dùng cùng thang |
| Controller → người đọc | `templates/report.md`; nội dung PR theo part `pr` |

## 2.8 Luồng tổng thể

```mermaid
flowchart TD
    I["dk:init (once)"] --> CFG[".dev-kit/config.yml + green baseline"]
    CFG --> T{"Ticket type"}
    T -- "Story" --> S["dk:story-runner"]
    T -- "Bug" --> B["dk:bug-fixer"]
    T -- "Tech debt" --> RF["dk:code-refactor"]
    T -- "Branch done, preparing PR" --> PP
    S --> PP["dk:pre-pr-check"]
    B --> PP
    RF --> PP
    PP --> OUT["Verdict GO/NO-GO + report + PR body"]
```
