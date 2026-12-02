<!-- i18n: source=docs/en/03-skills.md source_commit=v1.10.0 review=human -->
[English](../en/03-skills.md) | Tiếng Việt | [简体中文](../zh-CN/03-skills.md) | [日本語](../ja/03-skills.md)

> Bản dịch này có thể chậm hơn bản tiếng Anh; bản tiếng Anh ([docs/en/03-skills.md](../en/03-skills.md)) là bản chuẩn.

# 3. Skills

Bốn controller dùng chung các khối hành vi sau, đứng trước các bước riêng của từng controller:

| Khối | Ý nghĩa |
|---|---|
| **Parts** | Chỉ đọc một part khi một bước nhắc đến; part không phải là skill |
| **Rules** | Áp dụng các rule đang bật trong `rules/RULES.md`: F1, F2, C1, C2, G1, T1, S1, O1, và R1 trong pre-pr-check ([04](04-rules.md)) |
| **Graph** | Nếu repo có index codegraph/CRG thì dùng theo rule G1; nếu không thì bỏ qua |
| **Commands** | Lấy lệnh kiểm tra và base branch từ `.dev-kit/config.yml` nếu có; nếu không thì dùng `make check` hoặc lệnh test của repo, và `main` |
| **Outputs** | Mọi thứ được ghi vào `.dev-kit/` (rule O1); kết thúc bằng một báo cáo theo `templates/report.md`; mức độ nghiêm trọng dùng thang blocker/major/minor (rule S1) |

Các ví dụ dưới đây là **minh họa, chưa chạy** trên repo của bạn. Ví dụ thật nằm trong lab, xem [06](06-evidence.md).

---

## 3.1 `dk:init`

**Dùng khi:** dùng dev-kit lần đầu trên một máy hoặc một repo; để kiểm tra lại phần thiết lập; hoặc để chạy lại một phần: `dk:init index` (ví dụ trong một worktree mới), `dk:init baseline`, `dk:init standards [found|kit|own]`.

**Nguyên tắc:**
- **Probe trước, rồi hỏi từng câu một, theo thứ tự cố định.** Mỗi câu hỏi cho thấy những gì agent tìm thấy, rồi các lựa chọn đánh chữ: `A` là câu trả lời được khuyến nghị, ghi "(Recommended)" và viết đầy đủ nội dung, `B`–`D` là các phương án thật, dòng cuối luôn là "Other" để bạn tự gõ câu trả lời (qua công cụ chọn của CLI nếu có, như `ask_question` của Antigravity, `ask_user` của Copilot hay `ask` của omp; Antigravity tự thêm dòng "Write-in..." để tự gõ). Nó chờ câu trả lời của bạn rồi mới sang câu tiếp theo. "default" và "skip" luôn dùng được. Nó không bao giờ hỏi điều mà code đã trả lời.
- Chạy lại chỉ kiểm tra và bổ sung phần còn thiếu; không ghi đè file đã có.
- Cài bất cứ thứ gì hoặc đổi bất cứ thứ gì ngoài repo đều phải hỏi trước.
- `.dev-kit/` là của riêng bạn: không thứ gì nó tạo ra bị commit, và nó không bao giờ sửa file đang được git theo dõi như `.gitignore`.
- Nó không chứa logic của controller.

**Các bước và câu hỏi, theo thứ tự:**
1. **Công cụ graph:** kiểm tra bằng `scripts/install-graph-tools.sh --check`. *Chỉ hỏi nếu thiếu một công cụ:* có cài không? Nếu bạn từ chối, nó tiếp tục với "G1 off". Nó không bao giờ chạy `codegraph install` hay `code-review-graph install` (hai lệnh đó đăng ký MCP, hook và các file hướng dẫn).
2. **Probe, không hỏi:** lệnh, base branch, stack, những gì linter đã ép buộc, các file đã được theo dõi trong `.dev-kit/`, `GLOSSARY.md` của chính dự án, `docs/adr/`, `CONSTRAINTS.md`.
3. *Câu hỏi:* **lệnh và base branch** (xác nhận hoặc sửa). Base branch được đối chiếu với nhánh mà các PR gần đây merge vào, không chỉ dựa vào `origin/HEAD`; nếu hai nhánh khác nhau thì được hỏi thành lựa chọn, kèm ngày commit và số commit chênh lệch. Sau đó nó tạo `.dev-kit/` cùng một `.gitignore` chứa `*` và ghi `config.yml`.
4. *Câu hỏi:* **index graph** (mặc định có; dung lượng dự kiến khoảng 0,16 MB và 0,6 MB cho mỗi file được index, đo được 136 MB và 529 MB với ~850 file). Các thư mục index vẫn hiện trong `git status` (codegraph giữ `.gitignore` riêng của nó ở trạng thái hiện) được đưa vào file exclude của repo (`git rev-parse --git-path info/exclude`, dùng chung cho mọi worktree); không bao giờ thêm `.dev-kit/` vào đó.
5. **Baseline:** chạy test và build một lần, lưu output vào `.dev-kit/baseline-test.log` và `.dev-kit/baseline-build.log` để không phải chạy lại bộ test. *Chỉ hỏi nếu đỏ:* **dừng** (sửa trước) hoặc **chấp nhận làm baseline đã biết**, ghi vào `.dev-kit/baseline.md`; từ đó một lần chạy chỉ thất bại khi có test **ngoài** danh sách đó lỗi (rule B1). Nếu test **không chạy được** (package restore, xác thực, thiếu một service), nó nói rõ và hỏi dừng hay tiếp tục với baseline được đánh dấu `not-measured` trong `config.yml`; chạy lại `dk:init baseline` khi môi trường đã hoạt động.
6. **Tiêu chuẩn theo ba chặng** (bên dưới). Trước hết là một *câu hỏi:* **thiết lập nhanh hay chi tiết**: nhanh (Recommended) để agent tự lấy mọi dòng Recommended và chỉ hỏi một lần, kèm một lần đọc lại toàn bộ những gì sẽ ghi, dạng checklist với các mục Recommended đã tick sẵn (☑) và các mục còn lại chưa tick (☐); bạn sửa bằng `+ID`/`-ID` (dùng `file#ID` khi ID trùng với file khác) hoặc bằng một form chọn nhiều cho mỗi file kit, trong đó tick vào mục nào thì mục đó đổi trạng thái; chi tiết thì hỏi từng nhóm, có vòng lặp quy ước riêng và câu hỏi `CONSTRAINTS.md`. Baseline đỏ thì vẫn hỏi ở cả hai chế độ. Spec: [`skills/init/references/quick-setup.md`](../../skills/init/references/quick-setup.md); các lần chạy: [1.6.0](06-evidence.md#thiết-lập-nhanh-và-các-mục-không-đưa-ra-trên-omp-dev-kit-160), [1.7.0](06-evidence.md#checklist-tick-sẵn-và-form-tick-trên-omp-dev-kit-170).
7. *Câu hỏi:* **`CONSTRAINTS.md`** (tùy chọn, mặc định là không) → `.dev-kit/CONSTRAINTS.md`. Bỏ qua khi dự án đã có file riêng. Câu hỏi giải thích file này bổ sung gì cho repo của bạn (bên dưới).
8. **Báo cáo** `.dev-kit/init-report.md`, và kiểm tra `git status` không đổi.

**Tiêu chuẩn theo ba chặng** (thiết kế: [09](../en/09-init-and-standards.md), mục 9.6): những gì lượt quét tìm thấy trong code của bạn, những gì kit gợi ý, rồi những gì bạn tự thêm. Rule chỉ được viết cho những gì agent không thể biết hoặc đã bị thấy làm sai; không bao giờ về cách đặt tên hay style.
- **Probe trước:** linter và compiler bao phủ những gì; cấu trúc (các layer, cách truy cập dữ liệu, module, contract được expose, config, permission key), tìm bằng graph; các thư viện nội bộ (package nội bộ, bao nhiêu file dùng chúng so với các control của framework, các file gần đây dùng gì, danh sách component của chúng); sau đó là lịch sử git, bằng `scripts/history_scan.py`: các file hay đổi cùng nhau, các file đổi mỗi khi có file mới được thêm vào một thư mục, các loại file mà repo thường xuyên thêm (file mới nhất và cũ nhất của mỗi loại), các thư mục không đổi gì trong một năm. Lịch sử dưới 20 commit được báo là quá ngắn và không cho kết quả gì.
- **Mỗi câu hỏi một nhóm, như một buổi brainstorm:** danh sách của nhóm đó nêu chi tiết (từng mục: hỏi gì, vì sao, repo này vướng ở đâu, kèm các con số từ lệnh agent đã chạy; mỗi mục nói rõ có áp dụng cho stack này không, vì một file kit được đưa ra theo `applies_to` bất kể nền tảng; file kit được đánh dấu `validated` hoặc `experimental`), viết thành một tin nhắn bình thường chứ không chỉ nằm trong phần suy luận; các lựa chọn sau đó nêu từng mục được giữ hoặc tắt kèm vài chữ nói nó là gì, để chỉ riêng form cũng đủ để chọn; rồi một dòng **Recommended** với một lý do cho mỗi phần. "default" là nhận đúng dòng Recommended đang hiển thị, "skip" là không lấy gì, hoặc bạn trả lời từng mục. Mọi mục được giữ đều thuộc repo này; không có câu hỏi dự án hay team (hiện làm từng repo một). Một nhận định kiểu "X thay thế Y" mà không có bằng chứng sử dụng thì trở thành một lựa chọn để bạn quyết.
- **Chặng 1, tìm thấy trong code:**
  1. **Architecture:** probe chính là danh sách tiêu chuẩn (kit không có file architecture, theo nguyên tắc 0); những gì code lân cận đã cho thấy thì không được khuyến nghị;
  2. mỗi thư viện nội bộ là một nhóm (phiên bản cũ còn được phép không, control nào của framework vẫn được phép);
  3. **cách cũ và cách mới:** khi hai cách làm cùng một việc tồn tại song song, nêu số file dùng mỗi cách trong toàn repo và trong các file được thêm trong một năm gần đây; cách mới chỉ được khuyến nghị khi các file gần đây dùng nó rõ ràng, nếu không thì bạn chọn. Thư mục không đổi gì trong một năm thì được hỏi, không bao giờ được khuyến nghị;
  4. **file mẫu để làm theo:** với một loại file repo thường xuyên thêm, một file gần đây để các file mới làm theo; chỉ được đưa ra khi file mới nhất và cũ nhất của loại đó khác nhau về hình dạng (tối đa 5 loại);
  5. **các thay đổi đi cùng nhau** ("khi diff chạm X, …": bảng route thêm một dòng cho mỗi file mới, key được thêm ở mọi file ngôn ngữ, phiên bản ghim phải khớp với một file khác, file sinh tự động không được sửa tay, migration cần rollback): là một rule khi người viết phải làm thay đổi thứ hai, là kiểm tra chỉ dùng khi review khi chỉ cần xem lại; không bao giờ là cặp mà một công cụ đã báo, không bao giờ chỉ nhắc lại một rule.
- **Chặng 2, gợi ý từ kit:** mỗi file kit có mục Implement phù hợp với repo là một nhóm: `coding/review-basics`, `testing/basics`, `security/basics`, `ui/forms-and-actions`.
- **Chặng 3, của riêng bạn, theo vòng lặp:** các đề xuất khác từ probe cộng với văn bản tự do, cho quy ước khi viết code và cho những gì reviewer nên kiểm hoặc bỏ qua, rồi hỏi tiếp sau mỗi câu trả lời cho đến khi bạn nói không. Câu hỏi được dựng theo ngữ cảnh, không bao giờ là câu trống "còn gì nữa không?": điều vừa thêm, các rule đã giữ đang phủ những phần nào, tối đa 3 vùng chưa có rule nào kèm bằng chứng (ví dụ xử lý ngày giờ, kèm thư viện và số file), và một câu hỏi gọi tên các vùng đó.
- **Severity và Do not flag không được hỏi riêng:** mỗi mục được hiển thị kèm mức severity của nó (mục kit giữ nguyên mức của nó; agent đề xuất một mức cho mỗi rule của repo và bạn có thể đổi), và agent tự soạn danh sách Do-not-flag từ những gì linter, compiler và CI đã cưỡng chế, các dòng của kit và nhiễu của repo. Rule đã giữ được dùng khi viết code (story-runner, bug-fixer, code-refactor) và được kiểm khi review theo mức severity của nó (pre-pr-check), nên không điều gì bị hỏi hai lần; `review/finding-quality` luôn bật.
- **Một lần đọc lại, rồi ghi file:** mọi thứ được đọc lại cho bạn xác nhận, nhóm theo chặng, và được ghi vào file topic của thứ mà từng mục nói tới. Sau khi ghi, `scripts/check_standards.py` kiểm các file (frontmatter và `id` so với đường dẫn, glob `applies_to` so với file đang được track, tên các section, ID: chữ cái của topic cộng một số (`A` architecture, `C` coding, `U` ui, `O` ops…; `V` cho kiểm tra chỉ dành cho review), không trùng, mọi ID mà dòng Review nhắc tới đều được định nghĩa); agent sửa đến khi nó báo OK.
- **Những gì bạn tự thêm bằng lời được xác nhận trước:** agent soạn lại đúng dạng sẽ ghi (trigger, áp dụng ở đâu, chỉ code mới hay cả code cũ, ngoại lệ, mức độ), đối chiếu với code (bao nhiêu chỗ đang theo và bao nhiêu chỗ chưa, chỗ xung đột, công cụ hay rule đã giữ có phủ chưa, reviewer có kiểm được hay không) rồi hỏi "Có đúng ý bạn không?": giữ như bản nháp, hẹp hơn, rộng hơn, hoặc bạn sửa lại.
- **Không đưa ra:** mục kit mà lệnh kiểm cho thấy không có dấu hiệu trong code (kiểm tra phía server khi không có handler server, kiểm tra injection khi không có chỗ chèn HTML, URL, WebView, shell hay query, các mục testing khi không có test runner) thì không hỏi; nó được ghi trong một dòng kèm lệnh và số đếm, và bạn đưa lại được qua Other. Mục mà dấu hiệu phải đọc code mới biết (secret, dữ liệu cá nhân, nội dung lỗi) thì luôn hỏi.
- Không giới hạn số câu hỏi: vòng lặp kết thúc khi bạn nói không. Chạy headless thì nhận từng dòng Recommended và kết thúc vòng lặp. Làm lại một chặng bằng `dk:init standards found`, `dk:init standards kit` hoặc `dk:init standards own`.

**Tiêu chuẩn của kit** (tất cả là `experimental` cho đến khi đo trên các bug mới): `review/finding-quality` (luôn bật), `coding/review-basics`, `security/basics` (OWASP Top 10:2025, ASVS 5.0), `testing/basics`, `ui/forms-and-actions` (WCAG 2.2).

**`CONSTRAINTS.md` so với tiêu chuẩn.** Cả hai đều là phần tùy chọn trong thiết lập của bạn, nhưng chúng trả lời những câu hỏi khác nhau:

| | Tiêu chuẩn (`.dev-kit/standards/`) | `CONSTRAINTS.md` |
|---|---|---|
| Trả lời | Code trong repo này được viết như thế nào? | Một thay đổi phải tốt đến mức nào trước khi được ship? |
| Nội dung | Các rule agent không thể đoán, theo topic, có ID (ví dụ "dùng control nội bộ") | Các con số kèm lệnh kiểm tra từng con số (ví dụ "không có lỗi type: `tsc --noEmit`", "các dòng thay đổi được cover ≥ 80%"), một mức sàn luôn áp dụng (không thêm `@ts-ignore`, stub, test bị skip, secret mới), các ngoại lệ đã thống nhất |
| Dùng khi | Lập kế hoạch, viết code và review | Bước 1 của `dk:pre-pr-check`: thay đổi vi phạm nó là blocker |
| Mục đích | Code khớp với repo | Agent không thể lặng lẽ hạ chuẩn để được xanh |

Khi không có `CONSTRAINTS.md`, `dk:pre-pr-check` vẫn đánh dấu các skip, suppression mới, assert bị xóa và ngưỡng bị nới lỏng trong diff. File này bổ sung các cổng bằng số cho những chiều mà repo chưa kiểm tra (coverage, lỗi type, quét bảo mật, ngân sách hiệu năng hoặc accessibility). Nó tốn thêm tối đa bốn câu hỏi (những chiều nào, chặn hay chỉ cảnh báo, con số mục tiêu hoặc "đo hôm nay rồi giữ nguyên", lệnh kiểm tra chậm nhất có thể chấp nhận) và có thể cần cài thêm một công cụ, luôn hỏi trước. Lợi ích của nó chưa được đo trong lab dev-kit, vì vậy mặc định là không. Phần phỏng vấn đến từ part `constraint-driven-development` (agent-skills).

**Đầu ra:** `config.yml`, thư mục `.dev-kit/`, các tiêu chuẩn bạn đã chọn, báo cáo init, và tùy chọn `.dev-kit/CONSTRAINTS.md` cùng các index graph. Không có gì để commit.

---

## 3.2 `dk:bug-fixer`

**Dùng khi:** một ticket bug, kể cả bug hiệu năng (thứ gì đó chậm đi sau một thay đổi).

**Các bước:**
1. **Tái hiện và tìm nguyên nhân gốc.** Với bug khó hoặc bug hiệu năng, đọc part `systematic-debugging` hoặc `diagnosing-bugs` và làm theo.
2. **Viết regression test** fail đúng lý do → sửa tại nguyên nhân gốc → test chuyển xanh.
3. **Chạy các lệnh kiểm tra.** Commit trên feature branch (đang ở base branch thì tạo branch trước); message nêu nguyên nhân gốc.
4. **Chạy `dk:pre-pr-check`.**

**Đầu ra:** một commit sửa lỗi kèm test, một báo cáo, kết quả của pre-pr-check.

**Không có:** subagent tái hiện hay subagent sửa riêng (phiên bản cũ có, lab cho thấy chúng chỉ tốn thêm chi phí), và không dùng worktree.

```mermaid
flowchart LR
    A["Reproduce + root cause"] --> B["Red test"] --> C["Fix → green"] --> D["Checks + commit"] --> E["dk:pre-pr-check"]
```

**Ví dụ (minh họa):** ticket "Đơn hàng có 2 khuyến mãi bị tổng tiền hàng tụt về 0".
- Agent tìm thấy đoạn code cộng phần trăm của mọi khuyến mãi, trong khi quy tắc là chỉ lấy khuyến mãi cao nhất.
- Nó viết một test với hai khuyến mãi, 60% và 50% (đỏ), đổi code sang `max`, chạy các lệnh kiểm tra, và commit "fix: promotions must not stack".
- pre-pr-check: diff nhỏ nên nó tự self-review và viết báo cáo.

---

## 3.3 `dk:story-runner`

**Dùng khi:** một ticket feature/story.

**Các bước:**
1. **Làm rõ.** Nếu ticket mơ hồ, đọc part `grilling` và hỏi bạn theo lượt: mọi câu hỏi có thể hỏi ngay, đánh số, mỗi câu kèm câu trả lời đề xuất. Nếu có thuật ngữ nghiệp vụ mới, đọc thêm part `domain-modeling`. Chỉ khi không ai trả lời được (chạy headless) thì nó mới tự chọn một phương án hợp lý và đánh dấu là giả định.
2. **Viết spec** `.dev-kit/specs/<feature>.md` theo `templates/spec.md`: mục tiêu, quy tắc, interface, tiêu chí chấp nhận, ngoài phạm vi, và một mục **Decisions** (câu hỏi, câu trả lời, ai quyết định hoặc "assumption").
3. **Theo rule C1:**
   - **Việc nhỏ:** làm ngay trong session, test trước, mỗi hành vi một commit, trên feature branch: đang ở base branch thì tạo branch trước commit đầu tiên, vì `<base>...HEAD` rỗng thì pre-pr-check không có gì để review.
   - **Việc lớn** (hơn 3 task hoặc nhiều module): dùng các part theo thứ tự: `writing-plans` → `using-git-worktrees` → `subagent-driven-development`, dừng trước bước finishing của SDD. Bước 4 chạy `dk:pre-pr-check` trong worktree, trên feature branch, trước khi merge; chỉ khi GO thì `finishing-a-development-branch` mới đưa ra các lựa chọn (merge, PR, giữ branch) để bạn chọn; khi không có ai trả lời thì giữ nguyên branch.
4. **Chạy `dk:pre-pr-check`.**

```mermaid
flowchart TD
    A{"Ambiguous ticket?"} -- "Yes" --> G["grilling (+ domain-modeling)"] --> S
    A -- "No" --> S["Spec + Decisions"]
    S --> Z{"Large work?"}
    Z -- "No" --> D["Work in the session, tests first"]
    Z -- "Yes" --> P["writing-plans → worktree → SDD"]
    D --> PP["dk:pre-pr-check"]
    P --> PP
    PP -- "GO, large work" --> F["finishing (merge back)"]
```

**Ví dụ (minh họa):** ticket "Khách hàng nhập mã giảm giá khi thanh toán".
- grilling hỏi: một hay nhiều mã cho mỗi đơn, trừ trước hay sau thuế, và hiển thị gì khi mã không hợp lệ.
- Spec ghi các câu trả lời vào Decisions.
- Đây là việc nhỏ (1 module) nên làm trong session: mỗi rule một test, mỗi hành vi một commit; cuối cùng chạy pre-pr-check.

---

## 3.4 `dk:code-refactor`

**Dùng khi:** một ticket nợ kỹ thuật: tách, gộp hoặc chuyển module **mà không đổi hành vi**.

**Các bước:**
1. **Chốt interface mới.** Nếu ranh giới chưa rõ, đọc part `codebase-design`.
2. **Viết characterization test trước**, tại interface công khai, cố định hành vi hiện tại cho mọi đầu vào. Cố định cả hành vi trông như bug: ghi vào báo cáo là "suspect bug" và **không sửa** trong lúc refactor.
3. **Theo rule C1:** với việc nhỏ, đi từng bước nhỏ trong session, kiểm tra sau mỗi bước, commit từng bước (trên feature branch, đang ở base branch thì tạo trước). Với việc lớn, dùng các part SDD như story-runner.
4. **Chạy `dk:pre-pr-check`.** Review kiểm tra "không đổi hành vi" và interface bạn đã chốt.

**Vì sao cố định cả hành vi trông như bug:** trong lab, một ticket refactor được chấm bằng cách so sánh hành vi trước và sau trên 300 đầu vào ngẫu nhiên. Nếu bạn "tiện tay sửa bug" trong lúc refactor, hành vi sẽ đổi, và reviewer không thể phân biệt đâu là refactor, đâu là sửa bug.

---

## 3.5 `dk:pre-pr-check`

**Dùng khi:** branch đã xong và sắp mở PR. Ba controller kia tự gọi nó ở cuối; bạn cũng có thể gọi trực tiếp cho một branch do người viết.

**Chế độ report-only:** nếu yêu cầu nói "do not change code", nó không sửa file nào ngoài `.dev-kit/` và bỏ qua bước 4; nó vẫn ghi report, và xoá PR body cũ khi NO-GO.

**Các bước:**
1. **Chạy các lệnh kiểm tra ngay lúc này** và giữ output làm Evidence. Diff rỗng (đang ở chính base branch, hoặc đã merge rồi) thì dừng: không có gì để review, không có verdict. Review xét HEAD; thay đổi chưa commit được giữ nguyên và ghi tên trong report; khi đó checks chạy trên chúng chứ không phải HEAD, nên verdict là NO-GO cho tới khi bạn commit, và nó hỏi bạn trước khi sửa gì trong lúc còn các thay đổi đó. Một check fail ngoài baseline, hoặc không chạy được, tự nó làm verdict thành NO-GO. Đọc `git diff <base branch>...HEAD` để tìm dấu hiệu hạ tiêu chuẩn: test mới bị skip, thêm `noqa`/`ts-ignore`, xóa assert, hạ ngưỡng.
2. **Chọn mức review theo rule C2:**

   | Mức | Khi nào | Làm gì |
   |---|---|---|
   | Self-review | Diff ≤ 2 file và < 50 dòng (đo bằng `git diff --shortstat`) | Đọc part `code-review` và tự áp dụng hai trục của nó; không sinh subagent |
   | 1 reviewer | Mọi trường hợp còn lại | 1 subagent đa dụng đọc part `code-review` |
   | 4 reviewer | Bạn yêu cầu, hoặc diff đụng tới auth/quyền, secret, dữ liệu cá nhân, migration, config/env | Song song: 2 reviewer `code-review` (mỗi người một trục), `dk:security-auditor`, `dk:test-engineer` |

   Mỗi reviewer nhận phạm vi diff và nội dung spec/issue, và trả về `file:line | blocker/major/minor | lý do`.
3. **Gộp kết quả** vào một bảng theo thang blocker/major/minor. Nếu còn blocker nào mở, hoặc có check fail, thì `Verdict: NO-GO`; ngược lại là `GO`.
4. **Nếu có blocker:** đọc part `receiving-code-review`, sửa kèm bằng chứng (hoặc phản biện kèm lý do), commit từng bản sửa, rồi quay lại bước 1. Tối đa 2 vòng.
5. **Báo cáo kèm bảng finding.** Khi GO và không ở chế độ report-only, ghi `.dev-kit/reports/pr-body.md` theo part `pr` (Summary / Evidence / Merge Danger), trong đó Evidence là output của bước 1.

**Ví dụ (minh họa):** một branch "hoàn tiền một phần" đụng tới quyền và dữ liệu cá nhân nên chạy 4 reviewer. Kết quả là NO-GO với các blocker sau:
- một role không phải nhân viên vẫn có thể hoàn tiền;
- một khoản hoàn tiền có thể bị lặp lại nhiều lần;
- làm tròn lên thay vì xuống;
- email của khách hàng bị lộ vào audit log.

Kèm theo là bảng file:line và nội dung PR đã soạn.

---

## 3.6 Hai persona agent

| Agent | Kiểm tra gì | Nguồn |
|---|---|---|
| `dk:security-auditor` | OWASP, secret, xác thực/phân quyền, dependency có CVE | agent-skills |
| `dk:test-engineer` | Độ phủ, edge case, đường lỗi; test có thật sự kiểm tra đúng rule hay không | agent-skills |

Chúng chỉ được sinh ra khi pre-pr-check chọn mức 4 reviewer. Một persona không gọi persona khác.

---

## 3.7 `dk:brainstorm`

**Dùng khi:** bạn có một ý tưởng nhưng chưa có card rõ ràng, muốn so sánh các hướng làm và chốt thiết kế trước khi code. Đây không phải controller: nó không viết code, không commit, không viết report.

**Các bước:**
1. **Xem ý tưởng đụng tới đâu** (file, docs, commit gần đây). Ý tưởng trải trên nhiều subsystem độc lập thì được tách ra; làm từng cái một.
2. **Làm rõ** bằng part `grilling` (thêm `domain-modeling` nếu có thuật ngữ mới).
3. **Đề xuất 2–3 hướng làm** kèm trade-off, hướng được khuyến nghị đứng đầu; bạn chọn.
4. **Trình bày thiết kế theo từng phần**, mỗi phần được xác nhận rồi mới sang phần sau.
5. **Viết spec** `.dev-kit/specs/<feature>.md` theo `templates/spec.md`, `Status: draft`; hướng được chọn và các hướng bị loại ghi vào Decisions.
6. **Tự review** spec (placeholder, mâu thuẫn, phạm vi, chỗ mơ hồ), rồi bạn review file; khi bạn duyệt nó chuyển thành `Status: agreed` và đề nghị chạy `dk:story-runner`.

`dk:story-runner` dùng luôn spec đã `agreed` và đi thẳng tới rule C1. Chuyển thể từ `brainstorming` của Superpowers ([UPSTREAM.md](../../UPSTREAM.md)).

```mermaid
flowchart LR
    A["Context"] --> B["grilling"] --> C["2–3 approaches"] --> D["Design by section"] --> E["Spec (draft)"] --> F["Self-review + your review"] --> G["Status: agreed → dk:story-runner"]
```

---

## 3.8 `dk:ticket`

**Dùng khi:** bạn có một ticket trên Jira Cloud hoặc Azure DevOps và muốn đưa nó vào repo làm card cho một controller, hoặc muốn kéo một loạt "bug của tôi đang mở". Đây không phải controller: nó chỉ đọc board và ghi vào `.dev-kit/tickets/`; không triage, không sửa code, và không skill nào có sẵn phải đổi vì nó.

**Các bước:**
1. **Cấu hình board:** link đầy đủ thì kéo ngay; sau đó, nếu `.dev-kit/config.yml` chưa có phần `ticket:`, nó ghi phần này theo link và báo cho bạn.
2. **Credentials:** `scripts/ticket.py check`; Jira dùng API token bạn lưu bằng `ticket.py login jira` trong terminal của bạn, Azure DevOps dùng `az login` (hoặc PAT). Ảnh có link trỏ ra ngoài board được tải không kèm token; địa chỉ nội bộ (localhost, LAN) không bị chặn.
3. **Kéo** theo link hoặc key, hoặc **truy vấn** bằng JQL / WIQL viết từ lời bạn. Mỗi ticket giữ đúng những gì board hiển thị: các phần theo thứ tự của form thật (layout Azure DevOps được đọc, vì mỗi tổ chức tùy biến form), ảnh đúng vị trí, link (ticket liên quan, PR, commit), file đính kèm và comment theo thứ tự của board. Task hoặc Sub-task nằm dưới một story được ghi vào file của story, sau nội dung của story, có mục riêng và danh sách ticket con của story.
4. **Dịch** khi bạn muốn (`ticket.<lang>.md`, bản gốc vẫn là bản chuẩn; ticket đổi thì bản dịch bị đánh dấu cũ).
5. **Skill tiếp theo:** Bug → `dk:bug-fixer`, story → `dk:story-runner` (hoặc `dk:brainstorm` khi còn quá sơ sài), tech debt → `dk:code-refactor`, còn lại thì hỏi; `ticket.types` ghi đè. Với một ticket, nó đề nghị chạy luôn với file đó làm card.

```mermaid
flowchart LR
    A["Link / key / filter"] --> B["check credentials"] --> C["ticket.py fetch | query"] --> D[".dev-kit/tickets/KEY/ticket.md"] --> E["translate? (optional)"] --> F["next: dk:bug-fixer | story-runner | ..."]
```
