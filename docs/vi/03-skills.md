<!-- i18n: source=docs/en/03-skills.md source_commit=v1.37.0 review=human -->
[English](../en/03-skills.md) | Tiếng Việt | [简体中文](../zh-CN/03-skills.md) | [日本語](../ja/03-skills.md)

> Bản dịch này có thể chậm hơn bản tiếng Anh; bản tiếng Anh ([docs/en/03-skills.md](../en/03-skills.md)) là bản chuẩn.

# 3. Skills

Bốn controller dùng chung các khối hành vi sau, đứng trước các bước riêng của từng controller:

| Khối | Ý nghĩa |
|---|---|
| **Parts** | Chỉ đọc một part khi một bước nhắc đến; part không phải là skill |
| **Rules** | Áp dụng các rule đang bật trong `rules/RULES.md`: F1, F2, C1, C2, B1, G1, T1, S1, O1, H1 (chỉ khi có home của nhiều repo), và R1 trong pre-pr-check ([04](04-rules.md)) |
| **Graph** | Nếu repo có code graph thì dùng theo rule G1; nếu không thì bỏ qua |
| **Commands** | Lấy lệnh kiểm tra và base branch từ `.dev-kit/config.yml` nếu có; nếu không thì dùng nhánh mặc định của repo (`origin/HEAD`, không có thì `main`) và lệnh test của repo, và dừng lại với "chạy `/dk:init`" khi không tìm được một trong hai |
| **Outputs** | Mọi thứ được ghi vào `.dev-kit/` (rule O1); kết thúc bằng một báo cáo theo `templates/report.md`; mức độ nghiêm trọng dùng thang blocker/major/minor (rule S1) |

Các ví dụ dưới đây là **minh họa, chưa chạy** trên repo của bạn. Ví dụ thật nằm trong lab, xem [06](06-evidence.md).

---

## 3.1 `dk:init`

**Chỉ bạn mới chạy được** (từ 1.14.0): gõ `/dk:init` (`$dk:init` trong Codex). Init ghi `.dev-kit/`, chạy cả bộ test và có thể cài tool, nên agent và các skill khác không tự chạy nó (`disable-model-invocation`, và `allow_implicit_invocation: false` cho Codex); controller nào cần init thì bảo bạn chạy.

**Dùng khi:** dùng dev-kit lần đầu trên một máy hoặc một repo; để kiểm tra lại phần thiết lập; hoặc để chạy lại một phần: `dk:init index` (ví dụ trong một worktree mới), `dk:init baseline`, `dk:init standards`, `dk:init standards <một rule viết bằng lời>` (thêm một mục), `dk:init ticket` (kết nối hoặc đổi board kanban), `dk:init constraints`.

**Nguyên tắc:**
- **Probe trước, rồi hỏi từng câu một.** Mỗi câu hỏi cho thấy những gì agent tìm thấy, rồi các lựa chọn đánh chữ: `A` là câu trả lời được khuyến nghị, viết đầy đủ nội dung, dòng cuối là "Other" để bạn tự gõ câu trả lời (qua công cụ chọn của CLI nếu có, như `ask_question` của Antigravity, `ask_user` của Copilot hay `ask` của omp). "default" và "skip" luôn dùng được. Nó không bao giờ hỏi điều mà code đã trả lời.
- Chạy lại chỉ kiểm tra và bổ sung phần còn thiếu; không ghi đè file đã có.
- Cài bất cứ thứ gì hoặc đổi bất cứ thứ gì ngoài repo đều phải hỏi trước.
- `.dev-kit/` là của riêng bạn: không thứ gì nó tạo ra bị commit, và nó không bao giờ sửa file đang được git theo dõi như `.gitignore`.

**Các bước và câu hỏi, theo thứ tự** (một lần chạy đầy đủ hỏi tối đa sáu câu: lệnh, index, bộ test lớn, baseline đỏ, lần đọc lại tiêu chuẩn, có dùng kanban không; trả lời có ở câu cuối thì thêm tối đa ba câu):
1. **Công cụ graph:** kiểm tra bằng `scripts/graph.py check`. *Chỉ hỏi nếu thiếu Graphify:* có cài không? Nếu bạn từ chối, nó tiếp tục với "G1 off". Nó không bao giờ chạy lệnh `install` hay `hook` của Graphify (các lệnh đó đăng ký skill, hook và file hướng dẫn).
2. **Probe, không hỏi:** lệnh, base branch, stack, những gì linter đã ép buộc, các file đã được theo dõi trong `.dev-kit/`, `GLOSSARY.md` của chính dự án, `docs/adr/`, `CONSTRAINTS.md`.
3. *Câu hỏi:* **lệnh và base branch** (xác nhận hoặc sửa). Base branch được đối chiếu với nhánh mà các PR gần đây merge vào, không chỉ dựa vào `origin/HEAD`; nếu hai nhánh khác nhau thì được hỏi thành lựa chọn, kèm ngày commit và số commit chênh lệch. Sau đó nó tạo `.dev-kit/` cùng một `.gitignore` chứa `*` và ghi `config.yml`. Nếu runtime mặc định của máy không đúng phiên bản repo yêu cầu, phần chuyển phiên bản được ghi ngay trong từng lệnh, để phiên làm việc nào cũng chạy đúng.
4. *Câu hỏi:* **index graph** (mặc định có; dung lượng dự kiến khoảng 0,16 MB và 0,6 MB cho mỗi file nguồn được index). Các thư mục index vẫn hiện trong `git status` được đưa vào file exclude của repo (`git rev-parse --git-path info/exclude`, dùng chung cho mọi worktree); không bao giờ thêm `.dev-kit/` vào đó.
5. **Baseline:** khi có từ 500 file test trở lên, trước hết nó hỏi chạy test ngay (Recommended) hay **đo sau** (baseline `not-measured`; chạy `dk:init baseline` khi tiện). Nếu không, nó chạy test và build một lần, lưu output vào `.dev-kit/baseline-test.log` và `.dev-kit/baseline-build.log`. *Chỉ hỏi nếu đỏ:* **chấp nhận làm baseline đã biết** (Recommended) hoặc **dừng** (sửa trước), ghi vào `.dev-kit/baseline.md`; từ đó một lần chạy chỉ thất bại khi có test **ngoài** danh sách đó lỗi (rule B1). Nếu test **không chạy được** (package restore, xác thực, thiếu một service), nó thử lại một lần với phiên bản runtime mà repo ghi, rồi hỏi **sửa ngay** (Recommended: nó nói bạn cần làm gì, sau đó chạy lại baseline), đi tiếp với baseline được đánh dấu `not-measured`, hay dừng. Test không chạy được thì `dk:story-runner` không thể làm test trước. Khi không có ai trả lời, nó đi tiếp; chạy lại `dk:init baseline` khi môi trường đã hoạt động.
6. **Tiêu chuẩn:** probe, soạn nháp, một câu hỏi về luật riêng của bạn, một lần đọc lại dạng checklist (bên dưới). Spec: [`skills/init/references/standards.md`](../../skills/init/references/standards.md).
7. *Câu hỏi, tùy chọn:* **board kanban.** Bạn có dùng kanban cho repo này không? Không, hoặc để sau: không ghi gì. Có: Azure DevOps hay Jira Cloud, rồi board nào (org và project đọc từ git remote để bạn xác nhận, hoặc link của một ticket bất kỳ), ghi vào `ticket:` trong `config.yml`; sau đó kiểm tra đăng nhập, nếu chưa đăng nhập thì hướng dẫn bạn làm ngay hoặc để sau, trong terminal của bạn. Repo đã kết nối thì không hỏi. Cùng các bước với `dk:ticket`: [`connect.md`](../../skills/ticket/references/connect.md).
8. **Báo cáo** `.dev-kit/init-report.md`, và kiểm tra `git status` không đổi.

**Tiêu chuẩn** (thiết kế: [09](../en/09-init-and-standards.md)). Rule chỉ được viết cho những gì agent không thể tự học từ code khi đang làm một thẻ, hoặc đã bị thấy làm sai; không bao giờ về cách đặt tên, style, chỗ đặt file hay những gì công cụ đã cưỡng chế. Đây là một lượt với hai câu hỏi: luật riêng của bạn, rồi đến checklist.
- **Probe, không hỏi,** ưu tiên graph khi đã có index: thư viện nội bộ (package nội bộ, bao nhiêu file dùng chúng so với control của framework, các file gần đây dùng gì, danh sách component); những đường mà code mới phải đi qua (wrapper gọi backend, bảng permission key, chỗ đọc config) khi agent có thể đi vòng qua chúng; các thay đổi đi cùng nhau, từ `scripts/history_scan.py` (các file hay đổi cùng nhau, các file đổi mỗi khi có file mới được thêm vào một thư mục); những gì linter, compiler và CI đã cưỡng chế; và các file kit có `applies_to` khớp, với dấu hiệu (trigger) của từng mục được tra bằng lệnh (mục mà lệnh cho thấy không có dấu hiệu thì không được đưa ra và vào `standards.disable`).
- **Luật riêng của bạn, một câu hỏi mở:** bất kỳ luật nào bạn muốn cho repo này, không chỉ về code (author và dạng message của commit, branch, PR, ngôn ngữ, thư mục không được đụng vào), bao nhiêu luật cũng được trong một câu trả lời. Agent soạn mỗi luật thành một mục, đối chiếu với repo (bao nhiêu chỗ đang theo, công cụ hay code lân cận đã phủ chưa, reviewer kiểm bằng cách nào) và hiển thị nó đã tick sẵn trong lần đọc lại. "Chưa có" cũng là câu trả lời hợp lệ.
- **Một lần đọc lại:** một checklist với các mục được khuyến nghị đã tick (☑) và các mục còn lại chưa tick (☐), mỗi mục có ID, vài chữ mô tả, bằng chứng và, với mục của repo, mức severity và file; nhóm theo: luật riêng của bạn, tìm thấy trong code, từ kit, Do not flag. `A` ghi như đã tick; `B` dừng; Other nhận `+ID`/`-ID` (`file#ID` khi ID trùng), một dòng Do-not-flag bằng lời, hoặc thêm một luật nữa bằng lời của bạn. Chạy headless thì nhận `A`.
- **Gợi ý để bạn xác nhận:** bước dò còn tìm các thư mục chứa đồ dùng chung (luật chỉ ghi nơi cần tìm), các công cụ chỉ báo sau khi PR đã mở (công cụ quét, bot review), và cách viết PR ở repo này (mẫu PR, các PR đã merge gần đây nếu có công cụ dòng lệnh đã đăng nhập đọc được). Điều repo chứng minh được thì tick sẵn; điều chỉ là thói quen của các PR cũ thì ghi `habit` và không tick.
- **Severity và Do not flag được soạn sẵn, không hỏi riêng:** blocker khi dữ liệu bị ghi sai hoặc một contract bị phá, major khi người dùng thấy hành vi sai, minor cho phần còn lại; danh sách Do-not-flag lấy từ những gì công cụ đã cưỡng chế và các file kit được giữ.
- **Ghi và kiểm tra:** mỗi mục vào file topic của thứ nó nói tới, có ID (chữ cái của topic cộng một số: `A` architecture, `C` coding, `U` ui, `O` ops…; `V` cho kiểm tra chỉ dành cho review); `scripts/check_standards.py` kiểm các file và agent sửa đến khi nó báo OK.
- **Thêm về sau:** `dk:init standards <một rule viết bằng lời>` thêm một mục theo cùng cách, ví dụ sau khi review phát hiện một lỗi mà agent cứ lặp lại.

**Tiêu chuẩn của kit** (tất cả là `experimental` cho đến khi đo trên các bug mới): `review/finding-quality` (luôn bật), `coding/review-basics`, `security/basics` (OWASP Top 10:2025, ASVS 5.0), `testing/basics`, `ui/forms-and-actions` (WCAG 2.2).

**`CONSTRAINTS.md` so với tiêu chuẩn.** Cả hai đều là phần tùy chọn trong thiết lập của bạn, nhưng chúng trả lời những câu hỏi khác nhau:

| | Tiêu chuẩn (`.dev-kit/standards/`) | `CONSTRAINTS.md` |
|---|---|---|
| Trả lời | Code trong repo này được viết như thế nào? | Một thay đổi phải tốt đến mức nào trước khi được ship? |
| Nội dung | Các rule agent không thể đoán, theo topic, có ID (ví dụ "dùng control nội bộ") | Các con số kèm lệnh kiểm tra từng con số (ví dụ "không có lỗi type: `tsc --noEmit`", "các dòng thay đổi được cover ≥ 80%"), một mức sàn luôn áp dụng (không thêm `@ts-ignore`, stub, test bị skip, secret mới), các ngoại lệ đã thống nhất |
| Dùng khi | Lập kế hoạch, viết code và review | Bước 1 của `dk:pre-pr-check`: thay đổi vi phạm nó là blocker |
| Mục đích | Code khớp với repo | Agent không thể lặng lẽ hạ chuẩn để được xanh |

Khi không có `CONSTRAINTS.md`, `dk:pre-pr-check` vẫn đánh dấu các skip, suppression mới, assert bị xóa và ngưỡng bị nới lỏng trong diff. File này bổ sung các cổng bằng số cho những chiều mà repo chưa kiểm tra (coverage, lỗi type, quét bảo mật, ngân sách hiệu năng hoặc accessibility). Nó không thuộc `dk:init`: chạy `dk:init constraints` khi bạn cần. Nó tốn tối đa bốn câu hỏi (những chiều nào, chặn hay chỉ cảnh báo, con số mục tiêu hoặc "đo hôm nay rồi giữ nguyên", lệnh kiểm tra chậm nhất có thể chấp nhận) và có thể cần cài thêm một công cụ, luôn hỏi trước. Lợi ích của nó chưa được đo trong lab dev-kit. Phần phỏng vấn đến từ part `constraint-driven-development` (agent-skills).

**Đầu ra:** `config.yml`, thư mục `.dev-kit/`, các tiêu chuẩn bạn đã chọn, báo cáo init và các index graph; `.dev-kit/CONSTRAINTS.md` với `dk:init constraints`. Không có gì để commit.

---

## 3.2 `dk:bug-fixer`

**Dùng khi:** một ticket bug, kể cả bug hiệu năng (thứ gì đó chậm đi sau một thay đổi).

**Các bước:**
1. **Tái hiện và tìm nguyên nhân gốc.** Với bug khó hoặc bug hiệu năng, đọc part `systematic-debugging` hoặc `diagnosing-bugs` và làm theo. Sau đó `scripts/history.py <file>` cho biết những thẻ nào từng sửa file, kèm thẻ, spec và báo cáo, để biết quyết định cũ hoặc bản sửa dở dang trước khi sửa tiếp. Khi nguyên nhân nằm ở thứ không chạy được trên máy (thiết bị, trình duyệt hay bộ gõ, một dịch vụ khác), bản tái hiện chỉ là mô hình của nó: skill liệt kê các kiểu hoạt động có thể có (kiểu gây ra triệu chứng và kiểu hiện vẫn đúng) trong bảng **Reproduction** của báo cáo, chạy test từng kiểu trước và sau khi sửa, và nói rõ cùng với kết luận rằng chưa xác nhận trên hệ thống thật.
2. **Liệt kê nơi đang dùng code** sắp sửa (`scripts/graph.py users`, gồm cả template), rồi **viết regression test** fail đúng lý do → sửa tại nguyên nhân gốc → test chuyển xanh.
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
3. **Làm test trước** (part `test-driven-development`), lần lượt từng hành vi trong tiêu chí chấp nhận: viết test, chạy và thấy assertion trượt, viết code vừa đủ, thấy xanh, commit. Mỗi hành vi có một dòng trong bảng **Test first** của báo cáo (test, trích nguyên lỗi đỏ, commit), do `test_first.py` ghi ngay sau commit đó; `check_report.py` không cho qua báo cáo thiếu bảng này. Type, migration, bản dịch, cấu hình và layout thuần không cần test riêng. Cách chia việc theo rule C1: Trước khi sửa code có sẵn, nó tra các thẻ từng sửa file đó (`scripts/history.py`) và mọi nơi đang dùng nó (`scripts/graph.py users`). Trước khi viết component, directive hay hàm dùng chung mới, nó tìm trong repo xem đã có chưa, kể cả ở tính năng khác, rồi ghi ở dòng **Shared code** của báo cáo đã dùng lại gì hoặc vì sao phải viết riêng.
   - **Việc nhỏ:** chạy các vòng đó ngay trong session, trên feature branch: đang ở base branch thì tạo branch trước commit đầu tiên, vì `<base>...HEAD` rỗng thì pre-pr-check không có gì để review.
   - **Việc lớn** (hơn 3 task hoặc nhiều module): dùng các part theo thứ tự: `writing-plans` → `using-git-worktrees` → `subagent-driven-development`, dừng trước bước finishing của SDD. Bước 5 chạy `dk:pre-pr-check` trong worktree, trên feature branch, trước khi merge; chỉ khi GO thì `finishing-a-development-branch` mới đưa ra các lựa chọn (merge, PR, giữ branch) để bạn chọn; khi không có ai trả lời thì giữ nguyên branch.
4. **Dùng thử màn hình**, khi diff có đổi giao diện: mở lên, làm từng thao tác trong tiêu chí nghiệm thu bằng con trỏ và bàn phím thật, xem ảnh chụp, và sửa chỗ sai theo cách viết test trước (`rules/ui-check.md`). Báo cáo có dòng **UI check**; `check_report.py` không nhận "no screen changed" khi diff có file giao diện. Không mở được thì dòng đó ghi lý do và bạn được nhờ thử.
5. **Chạy `dk:pre-pr-check`.**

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
1. **Chạy các lệnh kiểm tra ngay lúc này** và giữ output làm Evidence. Diff rỗng (đang ở chính base branch, hoặc đã merge rồi) thì dừng: không có gì để review, không có verdict. Review xét HEAD; thay đổi chưa commit được giữ nguyên và ghi tên trong report; khi đó checks chạy trên chúng chứ không phải HEAD, nên verdict là NO-GO cho tới khi bạn commit, và nó hỏi bạn trước khi sửa gì trong lúc còn các thay đổi đó. Test fail ngoài baseline được chạy lại một lần trên nhánh gốc: ở đó cũng fail → ghi là lỗi đã biết và nêu tên trong report; ở đó pass → là lỗi mới, hoặc nếu test đó không kiểm tra phần bạn đã sửa thì nó hỏi bạn. Chỉ một lần chạy đó (`.dev-kit/base-test-<sha>.log`) quyết định; nó không chạy lại nhiều lần một test chập chờn, và `check_report.py` từ chối test "đã biết" nào không fail trong log đó mà bạn cũng chưa chấp nhận. Lỗi mới, hoặc check không chạy được, tự nó làm verdict thành NO-GO. Đọc `git diff <base branch>...HEAD` để tìm dấu hiệu hạ tiêu chuẩn: test mới bị skip, thêm `noqa`/`ts-ignore`, xóa assert, hạ ngưỡng.
2. **Chọn mức review theo rule C2:**

   | Mức | Khi nào | Làm gì |
   |---|---|---|
   | Self-review | Diff ≤ 2 file và < 50 dòng (đo bằng `git diff --shortstat`) | Đọc part `code-review` và tự áp dụng hai trục của nó; không sinh subagent |
   | 1 reviewer | Mọi trường hợp còn lại | 1 subagent đa dụng đọc part `code-review` |
   | 4 reviewer | Bạn yêu cầu, hoặc diff đụng tới auth/quyền, secret, dữ liệu cá nhân, migration, config/env | Song song: 2 reviewer `code-review` (mỗi người một trục), `dk:security-auditor`, `dk:test-engineer` |

   Mỗi reviewer nhận phạm vi diff, nội dung spec/issue và, khi có code graph, các file ngoài diff đang dùng hàm đã đổi (diff không cho thấy chúng; reviewer mở từng file). Kết quả trả về là `file:line | blocker/major/minor | lý do`. `check_report.py` từ chối self-review với diff lớn hơn mức này, trừ khi bạn yêu cầu.
3. **Gộp kết quả** vào một bảng theo thang blocker/major/minor. Nếu còn blocker nào mở, hoặc có check fail, thì `Verdict: NO-GO`; ngược lại là `GO`. Lỗi chắc chắn làm một tiêu chí nghiệm thu không đạt là blocker, và báo cáo ghi rõ các tiêu chí đã đạt hết chưa.
4. **Nếu có blocker:** đọc part `receiving-code-review`, sửa kèm bằng chứng (hoặc phản biện kèm lý do), commit từng bản sửa, rồi quay lại bước 1. Bản sửa cho blocker, major hoặc check fail được thêm một reviewer đọc lại (từ commit đã review gần nhất tới HEAD). Tối đa 2 vòng; lỗi mà lượt review cuối tìm ra được để mở trong report, không sửa thêm khi không còn ai đọc. `check_report.py` từ chối GO nếu bản sửa như vậy mới hơn commit ở dòng `Last review`.
5. **Báo cáo kèm bảng finding.** Khi GO và không ở chế độ report-only, ghi `.dev-kit/reports/<name>.pr-body.md` theo part `pr` (Summary / Evidence / Merge Danger), trong đó Evidence là output của bước 1.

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
1. **Xem ý tưởng đụng tới đâu** (file, docs, commit gần đây; có code graph thì xem bản đồ repo trước). Ý tưởng trải trên nhiều subsystem độc lập thì được tách ra; làm từng cái một.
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
1. **Cấu hình board:** link đầy đủ thì kéo ngay; sau đó, nếu `.dev-kit/config.yml` chưa có phần `ticket:`, nó ghi phần này theo link và báo cho bạn. Với key trần hoặc bộ lọc trong repo chưa có board, nó kết nối board cùng bạn trước, giống `dk:init ticket`; nó không tự đoán board.
2. **Credentials:** `scripts/ticket.py check`; Jira dùng API token bạn lưu bằng `ticket.py login jira` trong terminal của bạn, Azure DevOps dùng `az login` (hoặc PAT). Ảnh có link trỏ ra ngoài board được tải không kèm token; địa chỉ nội bộ (localhost, LAN) không bị chặn.
3. **Kéo** theo link hoặc key, hoặc **truy vấn** bằng JQL / WIQL viết từ lời bạn. Mỗi ticket giữ đúng những gì board hiển thị: các phần theo thứ tự của form thật (layout Azure DevOps được đọc, vì mỗi tổ chức tùy biến form), ảnh đúng vị trí, link (ticket liên quan, PR, commit), file đính kèm và comment theo thứ tự của board. Task hoặc Sub-task nằm dưới một story được ghi vào file của story, sau nội dung của story, có mục riêng và danh sách ticket con của story. Với sprint hoặc team viết bằng lời, nó tra tên đúng trên board trước (`ticket.py names`), và báo khi bộ lọc khớp nhiều ticket hơn số đã kéo. Ticket được xếp vào một thư mục cho mỗi Feature hoặc Epic (`1100-checkout/1200/`; không có thì vào `no-feature/`), và file index có một bảng cho mỗi nhóm. `ticket.group: sprint` gom theo sprint, `none` không gom. Ticket đã kéo trước đó giữ nguyên chỗ, nên đường dẫn trong spec và report vẫn đúng. Có thể đưa cả thư mục nhóm cho `dk:story-runner` làm card.
4. **Dịch** khi bạn muốn (`ticket.<lang>.md`, bản gốc vẫn là bản chuẩn; ticket đổi thì bản dịch bị đánh dấu cũ).
5. **Skill tiếp theo:** Bug → `dk:bug-fixer`, story → `dk:story-runner` (hoặc `dk:brainstorm` khi còn quá sơ sài), tech debt → `dk:code-refactor`, còn lại thì hỏi; `ticket.types` ghi đè. Với một ticket, nó đề nghị chạy luôn với file đó làm card.

```mermaid
flowchart LR
    A["Link / key / filter"] --> B["check credentials"] --> C["ticket.py fetch | query"] --> D[".dev-kit/tickets/GROUP/KEY/ticket.md"] --> E["translate? (optional)"] --> F["next: dk:bug-fixer | story-runner | ..."]
```
