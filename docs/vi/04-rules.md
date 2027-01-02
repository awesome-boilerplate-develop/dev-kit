<!-- i18n: source=docs/en/04-rules.md source_commit=v1.36.0 review=human -->
[English](../en/04-rules.md) | Tiếng Việt

> Bản dịch này có thể chậm hơn bản tiếng Anh; bản tiếng Anh là bản chính thức. Xem [bản tiếng Anh](../en/04-rules.md).

# 4. Rules

File gốc: [`rules/RULES.md`](../../rules/RULES.md). Tài liệu này giải thích vì sao có từng rule.

## 4.1 Nguyên tắc

- **Một rule chỉ được bật khi có bằng chứng:** hoặc làm kết quả đúng hơn, hoặc rẻ hơn mà không kém đi, trên những bài nó **chưa từng thấy**.
- **Rule ngắn và rẻ:** một hai câu trong skill, không phải một quy trình nhiều bước.
- **Rule sai thì sửa và ghi lý do** vào `RULES.md` và `CHANGELOG.md`.

## 4.2 Các rule đang bật

### F1: Controller owns the flow

> When a part finishes, continue with the controller's next step; ignore part instructions to stop, hand off or wait for another command.

**Vì sao:** part copy từ bộ gốc được viết cho ngữ cảnh của bộ đó. Trong lab, một controller chỉ dùng skill của Matt Pocock đã gọi `diagnosing-bugs`. Part này chẩn đoán đúng nguyên nhân rồi **dừng lại** ("dừng trước bước sửa theo đúng yêu cầu"), nên ticket không được sửa. Từ khi có rule này, lab chưa gặp lại trường hợp dừng giữa chừng nào.

**Loại:** phòng lỗi quy trình; không làm tăng chất lượng.

### F2: Finish in this turn

> Run subagents in the foreground and wait for them in this turn; never use ScheduleWakeup, Monitor, cron or background waits. The final reply states what was done, the verdict and the report path.

**Vì sao:** trong 4/34 lần chạy lab (v0.4.1–0.6.0), agent đã hẹn giờ để chờ reviewer. Có một lần câu trả lời cuối là "đã dừng vòng lặp tự động" thay vì một kết luận, dù file báo cáo đã đầy đủ. Người dùng thật sẽ không bao giờ thấy verdict.

**Loại:** phòng lỗi quy trình.

### G1: Code graph when built (optional)

> Graphify through `scripts/graph.py` only: local, no LLM. `ready` once per session (in a git worktree it builds the graph when the main checkout has one), `map` before planning, then `def`/`callees`/`importers` to find the way; before changing or deleting an existing function or field, `users` lists every place that uses it (grep finds, the graph sorts). `pre-pr-check` runs `review` once and gives the output to every reviewer.

**Từ 1.19.0 graph do Graphify dựng,** thay cho codegraph và code-review-graph; các lần chạy dưới đây dùng hai công cụ cũ. So sánh: [06](06-evidence.md).

**Bằng chứng (17 lần chạy SWE Django, Haiku 5.5):**

| | Không index | Có index |
|---|---|---|
| Bài giải được | 10/17 | 10/17 |
| USD/lần chạy | 0.033 | 0.034 |
| Lệnh codegraph / CRG thật sự chạy | 0 / 0 | 27 / 33 |
| Lệnh grep | 58 | 31 |

**0.8.0 (playbook, 17 lần chạy có index):** 12/17 với 0.031 USD/lần chạy, so với 10/17 và 0.034 của 0.7. Không tốn thêm; +2 bài nằm trong dao động.

**Loại:** trung tính; không đo được lợi hay hại. Giữ ở dạng tùy chọn vì rẻ và chỉ chạy khi bạn đã dựng index. Nên đo lại trên repo lớn hơn hoặc lạ hơn, nơi tìm code là phần khó.

### C1: Default to the direct path

> Do the work in this session. Use subagent-driven development (SDD) only for large work (more than 3 tasks or several modules).

**Vì sao:** SDD spawn một implementer và một reviewer cho từng task, chiếm phần lớn chi phí. Với cùng kết quả test ẩn:
- S1 giảm từ 0.463 xuống 0.062 USD;
- S2 giảm từ 0.227 xuống 0.064 USD.

**Loại:** tiết kiệm chi phí mà không làm kết quả kém đi.

### C2: Review depth

> Small diff (≤ 2 files, < 50 lines): self-review. Otherwise: one reviewer. Four reviewers only when the user asks, or the diff touches auth/permissions, secrets, personal data, migrations or config/env. Computing prices is not a trigger.

**Vì sao:**
- **4 reviewer không bắt thêm lỗi:** ở 3 ticket pre-PR có lỗi cài sẵn, lần chạy không có controller đã bắt đủ 5/5 lỗi trên mỗi ticket.
- **Không tính code tính tiền là rủi ro:** bản 0.4.0 coi phần tính giá là rủi ro. Vì app mẫu là app giỏ hàng, gần như ticket nào cũng chạy 4 reviewer; chi phí tăng 3–4 lần mà không tăng chất lượng.
- **Vẫn giữ 4 reviewer cho diff rủi ro:** đây là biên an toàn; lợi ích của nó chưa được đo.

**Loại:** tiết kiệm chi phí và giữ biên an toàn cho diff rủi ro.

## 4.3 Chuẩn (luôn bật)

### S1: One severity scale

> `blocker` (must fix before merge), `major` (should fix before merge), `minor` (optional). Map other labels: Critical/High → blocker; Important/Medium → major; Minor/Low/Info/Nit → minor. A certain finding that leaves an acceptance criterion of the card or spec unmet, in a case a user can reach in normal use, is a `blocker` whatever else it would be. Any open blocker → NO-GO.

**Vì sao:** các part copy từ bộ gốc dùng bốn thang khác nhau:
- reviewer của Superpowers: Critical/Important/Minor;
- `security-auditor`: Critical/High/Medium/Low/Info;
- `test-engineer`: thang ưu tiên riêng;
- controller: blocker/major/minor.

Gộp kết quả của chúng rất lẫn lộn. Từ 0.6.0, các prompt reviewer và agent persona đã được sửa để dùng chung một thang.

### O1: One personal output home

> dev-kit belongs to one developer and nothing it writes is committed. Everything goes under `.dev-kit/` (including the glossary, ADRs and `CONSTRAINTS.md` that parts produce), filled from `templates/`; `.dev-kit/.gitignore` (`*`) keeps the folder out of git. Never edit a tracked file for dev-kit's own bookkeeping: no `.gitignore`, `CLAUDE.md` or `AGENTS.md` changes; ignore local paths in `.git/info/exclude`. The project's own `GLOSSARY.md`, `docs/adr/` or `CONSTRAINTS.md` are read; changes to them are proposed, not made. Files are written in English whatever language the chat is in, unless you or a project standard ask for another.

**Vì sao:** lần rà soát ngày 2026-10-13 tìm ra 3 chỗ lệch.
- Ledger SDD được ghi ra `.superpowers/sdd/`.
- `code-review` không tìm spec trong `.dev-kit/specs/`.
- `constraint-driven-development` tự sửa `CLAUDE.md`.

Trong 1.1.0, kit trở nên hoàn toàn của riêng một người dùng: trước đó `dk:init` thêm các thư mục index vào `.gitignore` và hỏi nên commit gì, `using-git-worktrees` commit một thay đổi `.gitignore`, còn `domain-modeling` / `constraint-driven-development` tạo file ở gốc repo. Tất cả những thứ đó sẽ đi vào repository của team.

Với home của nhiều repo (H1) có một ngoại lệ: các file trong home (`home.yml`, `AGENTS.md`, `CLAUDE.md` và `.dev-kit/` của chính home) là để commit, và chính bạn commit.

### H1: Home of several repos

> When `scripts/home.py` finds a home, follow `rules/home.md`: the session stays in the home, one target repo per card, work and commits only there, shared screens run with the repos they need, and the `before_pr` commands of `home.yml` are part of the verdict. Without a home the rule does nothing.

**Vì sao:** agent mở trong một repo chỉ thấy repo đó, còn các rule hay hướng dẫn chạy dùng chung cho nhiều repo thì bị chép vào từng repo. Mẫu này được mô tả trong [The Home Repo Pattern](https://aihero.dev/the-home-repo-pattern). Cách thiết lập: [05](05-setup-and-usage.md).

### B1: Known-failure baseline

> If tests were already red at `dk:init` and you accepted them, `.dev-kit/baseline.md` lists them. A check passes when nothing fails outside the list. A failure outside it is run once on the base branch: it fails there too → recorded as known; else it is a blocker. Never add to the list to make a change pass.

**Vì sao:** khi thử trên một repo thật (một Angular micro-frontend, khoảng 9,500 spec), nhánh gốc đã có sẵn 290–303 spec fail. Không có rule này thì `dk:init` dừng và không controller nào chạy được. Lượt chạy trên nhánh gốc dành cho test chập chờn, thứ `dk:init` có thể bỏ sót vì chỉ chạy test một lần: nhánh gốc cũng fail thì chắc chắn không phải do nhánh của bạn. Nhánh gốc pass thì chưa chứng minh được gì, nên khi đó bạn quyết định.

## 4.4 Các rule đang tắt (thử nghiệm)

### Q1: Sibling check

> A new field or parameter must be handled wherever its siblings are handled: `__repr__`, `__eq__`, `deconstruct`, sync/async twins, docs, tests.

**Vì sao tắt:**
- Ở bài SWE 16560, rule này nâng tỉ lệ giải từ 3/6 lên 6/6. Riêng một dòng rule trong prompt, không cần controller, cũng đạt 6/6.
- Nhưng rule được viết **sau khi** thấy chính bài đó trượt. Trên 5 bài mới cùng dạng, nó đạt 10/15, còn không có rule là 11/16: không giúp gì.
- Đây là một ca **overfitting** (quá khớp).

### Q2: Read ADRs first; the newest decision wins

**Vì sao tắt:** ở một ticket có ghi chú cũ mâu thuẫn với ADR, lần chạy không có rule đã tự chọn đúng ADR. Chưa đo được tác dụng nào.

## 4.5 Cách thêm hoặc bật một rule

```mermaid
flowchart LR
    A["A real failure"] --> B["Write a 1–2 sentence rule"]
    B --> C["Test on that same task"]
    C --> D["Test on ≥ 5 NEW tasks of the same kind, ≥ 3 runs each"]
    D --> E{"New tasks no worse than baseline<br/>and a gain somewhere?"}
    E -- "Yes" --> F["Enable: record evidence in RULES.md + CHANGELOG"]
    E -- "No" --> G["Leave off, record the reason"]
```

Đo bằng lab của dev-kit (private):
- `scripts/run.sh` cho các ticket trên app mẫu;
- `scripts/run_swe.sh` cho các bài SWE-bench;
- biến thể `bsib` là mẫu cho cách thử "baseline + một dòng rule".
