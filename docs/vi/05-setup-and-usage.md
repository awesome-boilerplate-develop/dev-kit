<!-- i18n: source=docs/en/05-setup-and-usage.md source_commit=v1.37.0 review=human -->
[English](../en/05-setup-and-usage.md) | Tiếng Việt | [简体中文](../zh-CN/05-setup-and-usage.md) | [日本語](../ja/05-setup-and-usage.md)

> Bản dịch này có thể chậm hơn bản tiếng Anh; bản tiếng Anh ([docs/en/05-setup-and-usage.md](../en/05-setup-and-usage.md)) là bản chuẩn.

# 5. Cài đặt và sử dụng

## 5.1 Yêu cầu

| Mục | Ghi chú |
|---|---|
| Agent CLI | Claude Code là CLI tham chiếu (lab dùng 2.1.296). Codex, Copilot CLI, Antigravity (`agy`), OpenCode và omp có thể nạp kit (mục 5.2) |
| `git` | Bắt buộc |
| Lệnh kiểm tra của repo | `make check`, `npm test`, … `dk:init` phát hiện và ghi lại |
| `gh` | Tùy chọn; dev-kit không bao giờ tự mở PR |
| Graphify | Tùy chọn, cần `uv` hoặc `pipx`. `dk:init` kiểm tra bằng `scripts/graph.py check`; nếu thiếu thì hỏi, rồi cài bằng chính script đó và mặc định dựng code graph |

## 5.2 Cài đặt

dev-kit theo cách của Superpowers: **một bộ `skills/`, một manifest cho mỗi CLI**. Phần khác nhau giữa các CLI nằm trong [`harness/`](../../harness/README.md). Mỗi controller mở đầu bằng một đoạn **Harness**: trên CLI không thay thế `${CLAUDE_PLUGIN_ROOT}`, agent tự tìm thư mục kit (hai cấp trên `SKILL.md`, sau khi resolve symlink) và đọc ghi chú cho CLI của mình.

**Claude Code** (CLI tham chiếu):

```bash
claude plugin marketplace add awesome-boilerplate-develop/dev-kit
claude plugin install dk@dev-kit
```

Trong một session: `/plugin marketplace add awesome-boilerplate-develop/dev-kit`, rồi `/plugin install dk@dev-kit`. Để thử một bản checkout cục bộ mà không cài (ví dụ khi đang sửa kit): `claude --plugin-dir /path/to/dev-kit`.

Kiểm tra đã nạp chưa: trong một session, nhờ agent liệt kê các skill bắt đầu bằng `dk:`. Bạn phải thấy đủ 7: `dk:init`, `dk:brainstorm`, `dk:ticket`, `dk:story-runner`, `dk:bug-fixer`, `dk:code-refactor`, `dk:pre-pr-check`.

**Các CLI khác** (cài từ repo công khai ngày 2026-10-14; chi tiết và lưu ý nằm trong từng file dưới `harness/`):

| CLI | Lệnh cài | Ghi chú |
|---|---|---|
| Codex 0.160.1 | `codex plugin marketplace add awesome-boilerplate-develop/dev-kit` rồi `codex plugin add dk@dev-kit` | Codex cài một bản sao cho mỗi version ([codex.md](../../harness/codex.md)) |
| Copilot CLI 1.0.89 | `copilot plugin marketplace add awesome-boilerplate-develop/dev-kit` rồi `copilot plugin install dk@dev-kit` | Cài thẳng từ repo hoặc đường dẫn vẫn chạy nhưng được báo là đã deprecated ([copilot.md](../../harness/copilot.md)) |
| Antigravity 1.3.5 | `agy plugin install https://github.com/awesome-boilerplate-develop/dev-kit` | `agy` đăng ký cả `agents/` lẫn `rules/*.md` ([antigravity.md](../../harness/antigravity.md)) |
| omp 18.10.4 | `omp plugin marketplace add awesome-boilerplate-develop/dev-kit` rồi `omp plugin install dk@dev-kit` | omp đọc plugin của Claude Code; hai agent review xuất hiện dưới dạng named task agent ([omp.md](../../harness/omp.md)) |
| OpenCode 1.18.35 | clone repo, liên kết từng thư mục `skills/<name>` vào `~/.config/opencode/skills/` | Cho phép đọc thư mục kit bằng `permission.external_directory` ([opencode.md](../../harness/opencode.md)) |

Không hỗ trợ:
- **Gemini CLI:** từ 2026-06-18 Google đã chuyển người dùng gói miễn phí và Google One sang Antigravity CLI.
- **Cursor (bỏ từ 1.2.3):** chưa từng kiểm chứng được, vì `cursor-agent` cần đăng nhập.
- **pi (tạm gác):** pi 1.0.2 cài và nạp được kit, nhưng lõi pi không có công cụ subagent, nên mọi vai trò review sẽ phải chạy trong session chính; chế độ đó chưa được đo.

Các rule và bằng chứng lab của dev-kit được đo trên Claude. Với các CLI trong bảng, việc nạp kit đã được kiểm chứng; chất lượng review mới có một backtest, trên Codex, còn các CLI khác chưa đo ([06](06-evidence.md)).

## 5.3 Cài cho mọi project hay theo từng project

| Cách | Phạm vi | Ghi chú |
|---|---|---|
| `claude --plugin-dir /path/to/dev-kit` | Chỉ session đó | Nạp một bản checkout cục bộ; không đụng cấu hình; hợp khi đang sửa kit |
| `claude plugin install dk@dev-kit` | User (mọi project) theo mặc định | Lần cài báo `scope: user` (2026-10-14); tùy chọn chỉ cho project chưa được kiểm chứng ❓ |

Gợi ý: cài cho user của bạn, và chỉ chạy `dk:init` ở những repo bạn thực sự dùng. Đừng bật dev-kit trong `.claude/settings.json` dùng chung của một repo: đây là bộ công cụ cá nhân (rule O1).

## 5.4 Dùng cùng các plugin khác (Superpowers, code-review…)

**Không đụng tên:**
- Skill của một plugin luôn mang tên plugin làm tiền tố (`superpowers:…`, `code-review:…`, `dk:…`).
- Sub-skill của dev-kit nằm trong `parts/` và không được đăng ký thành skill.

**Bạn không cần tắt các plugin khác.** Lab đã chạy 3 thẻ (B1, S1, P2) với cấu hình global thật: 17 plugin, gồm Superpowers và `code-review` chính thức.
- **Chỉ các skill `dk:*` được gọi;** chất lượng giữ nguyên (3/3, 8/8, 5/5 defect).
- **Chi phí cao hơn khoảng 15–50%** so với chạy cô lập, vì mỗi plugin được bật đều thêm mô tả skill và hook vào context.

**Nên biết:**
- **Bài test đó gọi skill theo tên** (`Use skill dk:…`). Nếu bạn chỉ nói chung chung ("fix this bug"), Superpowers có thể thắng ở khâu chọn skill nhờ hook `SessionStart` (`using-superpowers`). Chưa đo ❓. Gọi controller theo tên là cách an toàn.
- **Để tiết kiệm context,** chỉ bật các plugin bạn cần trong project đó.

## 5.5 Cài công cụ graph bằng script

```bash
python3 /path/to/dev-kit/scripts/graph.py check      # is the pinned version installed?
python3 /path/to/dev-kit/scripts/graph.py install    # install it when it is missing
```

| Công cụ | Version được ghim | Cài bằng |
|---|---|---|
| Graphify (`graphifyy` trên PyPI) | 0.9.133 | `uv tool`; chuyển sang `pipx` nếu thiếu uv. Nằm trong thư mục riêng `~/.dev-kit/tools/graphify-0.9.133/` (khoảng 120 MB) |

**Lưu ý:**
- **graphify bạn đã có thì để nguyên** và không được dùng: kit luôn gọi bản của riêng nó.
- **Script không đăng ký MCP server, skill hay hook nào** (nó không bao giờ chạy `graphify install`), và không truyền API key, nên không có gì được gửi cho LLM.
- **Nâng cấp từ 1.18 trở về trước:** codegraph và code-review-graph không còn được dùng. Chạy `/dk:init` một lần; khi thấy `.codegraph/` hoặc `.code-review-graph/`, nó tự cài Graphify, dựng graph mới rồi xóa các thư mục cũ, không hỏi lại.
- **`dk:init` gọi script này** sau khi hỏi bạn. Bạn cũng có thể tự chạy.

## 5.6 Nếu bạn không cài công cụ graph

**Việc chạy không bị ảnh hưởng:** mọi controller vẫn làm đủ các bước. Chỉ rule G1 tắt:
- agent chỉ tìm code bằng grep và đọc file;
- `pre-pr-check` không có danh sách các hàm đã đổi mà chưa test nào nhắc tên.

Lab đã đo 17 tác vụ SWE Django (Haiku): có và không có index đều giải được 10/17, với cùng chi phí. Thay đổi duy nhất là agent dùng grep ít hơn khoảng một nửa. Lợi ích có thể rõ hơn ở repo lớn hoặc lạ, nơi việc tìm code là phần khó; điều này chưa được đo ❓.

## 5.7 Lần đầu trên một repo

```text
/dk:init
```

Trên Codex gõ `$dk:init`; bảng bên dưới có lệnh cho từng CLI. Từ 1.14.0 chỉ bạn mới khởi động được `dk:init`: agent không tự gọi nó được, nên hãy gõ lệnh thay vì nhờ agent bằng lời.

Agent probe repo trước, rồi hỏi từng câu một, theo thứ tự: lệnh và base branch, index graph, chạy test ngay hay đo sau (chỉ khi có từ 500 file test trở lên), baseline (chỉ khi nó đỏ), luật riêng của bạn cho repo này (loại nào cũng được, ví dụ author của commit; "không có" cũng được), một checklist tiêu chuẩn với các mục được khuyến nghị đã tick sẵn (những gì probe tìm thấy trong code của bạn, những gì kit gợi ý, danh sách Do-not-flag; bạn thêm hoặc bỏ mục), và cuối cùng là bạn có dùng kanban không (tùy chọn; Azure DevOps hoặc Jira Cloud). Mỗi câu hỏi cho thấy bằng chứng và một câu trả lời Recommended; hãy trả lời "default", "skip" hoặc câu trả lời của bạn. Nó tạo `.dev-kit/` (được git bỏ qua, không có gì để commit). Để làm lại một phần sau này: `dk:init index`, `dk:init baseline`, `dk:init standards`, `dk:init ticket` (kết nối hoặc đổi board); để thêm một rule: `dk:init standards <rule viết bằng lời>`; cho mức chuẩn chất lượng tùy chọn: `dk:init constraints`.

**Khởi động `dk:init` trên từng CLI** (dev-kit 1.4.x, các lần chạy ngày 2026-10-15 trên một repo private; thêm "hỏi và trả lời bằng tiếng Việt" vào tin nhắn đầu nếu muốn):

| CLI | Tin nhắn đầu | Câu hỏi trong phiên tương tác | Mỗi lượt một lệnh (headless) |
|---|---|---|---|
| Claude Code | `/dk:init` (Claude Code có `init` riêng của nó) | chưa chạy với 1.4.x | `claude -p … --resume <session>`: mỗi lượt một câu hỏi, lựa chọn dạng chữ (đã kiểm) |
| Codex | `$dk:init` | chưa chạy với 1.4.x | `codex exec` rồi `codex exec resume <id> "<câu trả lời>"`: mỗi lượt một câu hỏi (đã kiểm); `resume` nhận `-c sandbox_mode=…`, không nhận `-s` |
| Copilot CLI | `/dk:init` | form `ask_user` (đã kiểm) | `copilot -p` lấy mọi mặc định và không hỏi gì (đã kiểm) |
| Antigravity | `/dk:init`, mở bằng `agy -i` | form `ask_question` có dòng "Write-in…" (đã kiểm) | `agy -p` tự bỏ qua các form và lấy mọi mặc định (đã kiểm) |
| OpenCode | `/init …` (skill không có namespace; trong `opencode run` lệnh này nạp được skill) | chưa chạy | `opencode run` rồi `opencode run -c "<câu trả lời>"`: mỗi lượt một câu hỏi (đã kiểm); trước đó cho phép thư mục kit trong `external_directory` ([opencode.md](../../harness/opencode.md)) |
| omp | `/dk:init` | chưa chạy với 1.4.x | `omp -p` rồi `omp -p -c "<câu trả lời>"`: mỗi lượt một câu hỏi (đã kiểm) |

Khi dùng thật, hãy chạy phiên tương tác và tự trả lời; các chế độ headless dành cho kiểm tra bằng script.

## 5.8 Dùng hằng ngày

Gọi một controller theo loại thẻ và dán thẻ vào:

```text
Use skill dk:bug-fixer for this card:
<card text / issue link>
```

| Loại thẻ | Skill |
|---|---|
| Feature/story | `dk:story-runner` |
| Bug, vấn đề hiệu năng | `dk:bug-fixer` |
| Nợ kỹ thuật, refactor | `dk:code-refactor` |
| Branch đã xong, kiểm tra trước PR | `dk:pre-pr-check` |
| Kiểm tra branch của người khác mà không sửa | `dk:pre-pr-check`, kèm câu "report only, do not change code" |

**Để review sâu hơn mặc định:** nói rõ "review with all 4 reviewers" (rule C2).

**Output cần xem:**
- `.dev-kit/reports/<name>.md`: đã làm gì, vì sao, các lệnh đã chạy và kết quả;
- `.dev-kit/reports/<name>.pr-body.md`: nội dung PR đã soạn (chỉ khi GO);
- `.dev-kit/pr-findings.md`: những gì công cụ quét và bot review báo trên các PR của bạn, ghi lại trước mỗi lần sửa; luật nào gặp ở từ 2 PR thì được gợi ý thành standard, và chỉ ghi khi bạn đồng ý;
- `.dev-kit/specs/` (story): đặc biệt là mục **Decisions**, để xem agent đã chốt những gì;
- các commit trên branch hiện tại. dev-kit không push và không mở PR.

### Ticket từ Jira hoặc Azure DevOps (`dk:ticket`)

Đưa cho `dk:ticket` link của ticket (`https://<site>.atlassian.net/browse/PROJ-42`, `https://dev.azure.com/<org>/<project>/_workitems/edit/1234`) hoặc nhờ nó lấy "các bug đang mở của tôi". Nó ghi `.dev-kit/tickets/<group>/<KEY>/ticket.md`, hỏi có cần bản dịch không, và nêu skill nên chạy tiếp, ví dụ `/dk:story-runner .dev-kit/tickets/1100-checkout/1200/ticket.md`. Các controller không thay đổi: file này chính là card bạn đưa cho chúng.

`dk:init` hỏi về board ở câu cuối cùng; `/dk:init ticket` kết nối hoặc đổi board sau này. Nếu bạn đã bỏ qua, link ticket vẫn dùng được ngay, còn với key trần hoặc bộ lọc thì `dk:ticket` kết nối board cùng bạn trước.

Đăng nhập một lần cho mỗi site hoặc organisation, trong terminal của chính bạn (agent không bao giờ thấy token):

| Board | Cách làm |
|---|---|
| Jira Cloud | `python3 <dev-kit>/scripts/ticket.py login jira --site <site>.atlassian.net`: email và API token tạo ở https://id.atlassian.com/manage-profile/security/api-tokens, lưu trong `~/.dev-kit/credentials.json` (quyền 600). Hoặc đặt `JIRA_EMAIL` và `JIRA_API_TOKEN` |
| Azure DevOps | `az login` (thêm `--tenant <tenant>` với tài khoản công ty); Azure CLI tự làm mới token. Nếu az đang đăng nhập bằng một tài khoản không vào được organisation này, hãy dùng PAT (cách sau): chạy lại `az login` sẽ đổi tài khoản đang dùng của cả máy. Không có Azure CLI: `ticket.py login azure --org <org>` với PAT quyền Work Items (Read) tạo ở `https://dev.azure.com/<org>/_usersSettings/tokens`, hoặc `AZURE_DEVOPS_EXT_PAT` |

Hai tài khoản trên cùng một site: `--profile <name>` khi đăng nhập và `ticket.profile: <name>` trong `.dev-kit/config.yml` của repo. `ticket.py check` cho biết repo đang dùng tài khoản nào. Lệnh này cũng kiểm tra project có tồn tại không.

### Nhiều repo từ một home

Làm việc với nhiều repo trong một phiên: mở agent trong một **home**, tức thư mục có `home.yml`, rồi nêu card. Repo đứng một mình không cần phần này.

| Trong home | Chứa gì |
|---|---|
| `home.yml` | Các repo, mỗi repo phụ trách gì, repo nào chạy cùng nhau (`templates/home.yml`) |
| `AGENTS.md` | Ngắn gọn: "các repo nằm trong home.yml; làm việc bằng các skill dk" |
| `repos/` | Các repo, mỗi repo có git và `.dev-kit/` riêng |
| `.dev-kit/config.yml` | Phiên bản dev-kit và board dùng chung cho mọi repo. Ticket được kéo về đây, còn repo chỉ được chọn khi làm card. Repo dùng board khác thì khai báo trong config của chính nó |
| `.dev-kit/init-report.md` | Những gì `dk:init home` đã tìm thấy và đã hỏi, và các repo đã thiết lập sau đó |
| `.dev-kit/standards/` | Rule dùng chung cho mọi repo, theo định dạng của `templates/standard.md` |
| `.dev-kit/docs/` | Cách chạy các repo cùng nhau, các quyết định cho cả hệ thống, những việc dễ nhầm repo (`which-repo.md`) |
| `.dev-kit/specs/` | Spec trải trên nhiều repo |

Home tạo bằng bản cũ có `standards/`, `docs/` và `work/` ở gốc; chúng vẫn dùng được.

**Đặt các repo ở đâu:** tốt nhất là trong `repos/`. Khi đó thư mục gốc chỉ còn file của home, và một dòng ignore là đủ cho mọi repo. Nếu các repo đang nằm ngay trong thư mục, `/dk:init home` gợi ý chuyển chúng vào đó và chỉ làm khi bạn đồng ý; thay đổi chưa commit và các git worktree được chuyển theo. Repo để nguyên chỗ cũ vẫn dùng như thường. Với home đã thiết lập xong: "move the repos into repos/".

1. Trong thư mục chứa các repo của bạn, chạy `/dk:init home`. Nó tìm các repo nằm ngay trong đó và sâu thêm một cấp thư mục, hỏi từng câu một rồi ghi các file ở trên; không ghi đè gì. Nó cũng biến thư mục này thành một git repo trên máy bạn, với các repo bên trong nằm trong `.gitignore`, và commit một lần đầu các file vừa ghi; không có remote, không push, commit thứ hai lưu những gì việc thiết lập các repo đã đổi ở đó, còn các thay đổi về sau do bạn commit. `.dev-kit/` của chính home, gồm cả ticket, nằm trong git này; hãy thêm `/.dev-kit/tickets/` vào `.gitignore` trước khi thêm remote. Nếu thư mục đã là git repo, nó chỉ thêm các dòng ignore còn thiếu. Các file viết bằng tiếng Anh dù bạn chat bằng ngôn ngữ nào, trừ khi bạn yêu cầu ngôn ngữ khác. Repo chưa có ở đó: đưa link git, nó clone vào `repos/`, hoặc cạnh các repo bạn đang có, bằng đăng nhập git sẵn có của bạn. Với home lấy về từ git, nó đề nghị clone các repo mà `home.yml` nêu. Repo nằm ở nơi khác: đưa đường dẫn cho nó (`path:` nhận đường dẫn tương đối, tuyệt đối hoặc `~`), và xem "Repo nằm ngoài home" bên dưới. Bạn cũng có thể chép `templates/home.yml` rồi tự điền. Trước commit đầu tiên đó, nó hỏi các quy tắc của bạn cho mọi repo (tác giả commit, mẫu message, dòng AI, PR); chúng được ghi một lần trong `.dev-kit/standards/` của home, và commit đó cũng theo chúng.
2. Sau đó nó đề nghị thiết lập lần lượt mọi repo chưa có `.dev-kit/`; nếu dừng giữa chừng, chạy lại `/dk:init home` để làm tiếp phần còn lại. Nó cũng đề nghị cập nhật các repo do bản dev-kit cũ thiết lập: thêm thiết lập còn thiếu, giữ nguyên quy tắc, ticket và danh sách lỗi đã biết, không chạy test. Với một repo riêng, kể cả repo thêm sau này: "use dk:init for the repo charts". Các skill sẽ báo khi có repo mới hoặc repo chưa thiết lập. Việc thiết lập một repo nối cả hai chiều: `home:` trong `.dev-kit/config.yml` của repo trỏ về home, còn home có thêm repo trong `home.yml` nếu trước đó chưa có, và một dòng trong `.dev-kit/init-report.md`. Lệnh, base branch, baseline và các rule chỉ của repo đó vẫn nằm ở đó. Khi mọi repo đã thiết lập xong, nó gợi ý chuyển các quy tắc lặp lại ở mọi repo về home.
3. `python3 <dev-kit>/scripts/home.py check` liệt kê những gì còn thiếu; `home.py show` liệt kê các repo và tình trạng của chúng.
4. Trong home: `Use dk:story-runner for <card>, repo charts`. Nếu không nêu tên repo, agent đề xuất một repo và hỏi bạn.

**Repo nằm ngoài home:** nên đặt repo trong home khi có thể; để ở nơi khác vẫn được nhưng phải cấp quyền. CLI chỉ được làm việc thoải mái trong thư mục nơi nó được mở, nên nó hỏi, hoặc từ chối, trước khi sửa một repo ở nơi khác. Hãy cho phép các thư mục đó một lần. Trong Claude Code: `permissions.additionalDirectories` trong `.claude/settings.local.json` của home, là danh sách đường dẫn tuyệt đối (`/dk:init home` in sẵn cho bạn), hoặc `/add-dir <path>` cho một phiên. Đường dẫn tuyệt đối chỉ đúng trên máy của bạn; với home dùng chung, hãy dùng đường dẫn tương đối và thêm `clone:`.

Sau đó:
- **Code nằm ở đâu:** card nhỏ được tạo branch ngay trong checkout của repo khi checkout đang rảnh. Card lớn, hoặc checkout đang có việc dở của bạn, thì dùng git worktree trong repo đó. `worktree: always` trong config của repo yêu cầu luôn tạo worktree.
- **Màn hình cần nhiều repo** (một shell và các micro-frontend): `run:` nêu file hướng dẫn cách khởi động, `run_with:` nêu các repo chạy cùng. Bước kiểm tra UI mở màn hình trong shell và chứng minh nó đang chạy code của card này.
- **`before_pr:`** các lệnh ở đây (một lần scan, một lần build đầy đủ) phải đạt, nếu không verdict là NO-GO.
- **Card chạm nhiều repo** được làm lần lượt từng repo; câu trả lời nêu các phần còn lại.

## 5.9 Ghi nhật ký dùng thử

Với mỗi thẻ, ghi một dòng vào bản sao của [`templates/dogfood-log.md`](../../templates/dogfood-log.md):
- đường đi đã chọn (trực tiếp hay SDD, độ sâu review);
- có phải làm lại không;
- review thực sự bắt được gì;
- chi phí;
- quy trình có gây vướng không.

Cuối tuần, trả lời 4 câu hỏi ở cuối template. Đây là dữ liệu chính để quyết định bước tiếp theo, vì lab không đo được "có ích với người thật".

## 5.10 Khi có sự cố

| Triệu chứng | Kiểm tra |
|---|---|
| Không thấy skill `dk:*` nào | Plugin đã được nạp chưa (`--plugin-dir` hoặc `/plugin`)? Đường dẫn đúng chưa? |
| Agent gọi `superpowers:…` thay vì theo controller | Gọi `dk:<controller>` theo tên; nếu vẫn bị chen ngang, tắt Superpowers trong project đó (5.4) |
| Controller dừng giữa chừng | Báo lại kèm transcript; rule F1 lẽ ra đã ngăn việc này |
| Bốn reviewer chạy trên một diff bình thường | Kiểm tra diff có đụng tới auth/secret/dữ liệu cá nhân/config/migration không; nếu không thì đó là lỗi trong việc áp dụng rule C2 |
| Báo cáo không có output của lệnh kiểm tra | Lệnh trong `.dev-kit/config.yml` sai hoặc thiếu: chạy lại `dk:init` |
