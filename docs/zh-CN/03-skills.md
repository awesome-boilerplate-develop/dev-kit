<!-- i18n: source=docs/en/03-skills.md source_commit=v1.36.0 review=machine -->
[English](../en/03-skills.md) | [Tiếng Việt](../vi/03-skills.md) | 简体中文 | [日本語](../ja/03-skills.md)

> 本译文可能滞后于英文版；以英文版为准：[03-skills.md](../en/03-skills.md)。

# 3. Skills

四个 controller 在各自的步骤之前，共享同样的行为块：

| 块 | 含义 |
|---|---|
| **Parts** | 只有当某个步骤提到某个 part 时才去读它；part 不是 skill |
| **Rules** | 应用 `rules/RULES.md` 中开启的 rule：F1、F2、C1、C2、B1、G1、T1、S1、O1、H1（仅在有多仓库 home 时），pre-pr-check 中还有 R1（[04](../en/04-rules.md)，英文） |
| **Graph** | 如果仓库有代码图，按 rule G1 使用；没有则跳过 |
| **Commands** | 如果存在 `.dev-kit/config.yml`，从中取检查命令和基础分支；否则使用仓库的默认分支（`origin/HEAD`，没有则 `main`）和测试命令，任一找不到时停下并提示运行 `/dk:init` |
| **Outputs** | 一切都写入 `.dev-kit/`（rule O1）；最后按 `templates/report.md` 出一份报告；严重程度使用 blocker/major/minor 分级（rule S1） |

下面的示例是**示意，并未运行**在你的仓库上。真实示例在 lab 中，见 [06](../en/06-evidence.md)（英文）。

---

## 3.1 `dk:init`

**只能由你启动**（从 1.14.0 起）：输入 `/dk:init`（Codex 中为 `$dk:init`）。它会写 `.dev-kit/`、运行整个测试套件并可能安装工具，所以代理和其他技能不会自行启动它（`disable-model-invocation`，Codex 用 `allow_implicit_invocation: false`）；需要它的控制器会提示你运行。

**使用场景：** 在一台机器或一个仓库上首次使用 dev-kit；重新检查设置；或重新运行其中一部分：`dk:init index`（例如在新的 worktree 中）、`dk:init baseline`、`dk:init standards`、`dk:init standards <用文字写的规则>`（新增一个条目）、`dk:init ticket`（连接或更换看板）、`dk:init constraints`。

**原则：**
- **先探查，再一次问一个问题。** 每个问题先给出 agent 找到的内容，然后是带字母的选项：`A` 是推荐答案，完整写出内容；最后一行是 "Other"，供你填写自己的答案（如果 CLI 有选择工具就用它，例如 Antigravity 的 `ask_question`、Copilot 的 `ask_user` 或 omp 的 `ask`）。"default" 和 "skip" 始终可用。代码已经能回答的，它不会问。
- 重新运行只检查并补上缺少的部分，不会覆盖已有文件。
- 安装任何东西或修改仓库之外的任何东西，都要先询问。
- `.dev-kit/` 属于你个人：它创建的东西都不会被提交，也从不编辑 `.gitignore` 等被跟踪的文件。

**步骤与问题，按顺序**（完整运行最多问六个问题：命令、索引、大型测试套件、红色 baseline、standards 读回、是否使用看板；最后一题答“是”会再多最多三个问题）：
1. **Graph 工具：** 用 `scripts/graph.py check` 检查。*仅当缺少 Graphify 时提问：* 是否安装？如果你拒绝，就以 "G1 off" 继续。它从不运行 Graphify 自己的 `install` 或 `hook` 命令（它们会注册 skill、hook 和指令文件）。
2. **探查，不提问：** 命令、基础分支、技术栈、linter 已经强制执行的内容、`.dev-kit/` 下已被跟踪的文件、项目自己的 `GLOSSARY.md`、`docs/adr/`、`CONSTRAINTS.md`。
3. *提问：* **命令和基础分支**（确认或更正）。基础分支不仅看 `origin/HEAD`，还会与最近的 pull request 合并到的分支对照；两者不一致时，附上日期和提交数作为选项来问。然后创建 `.dev-kit/`（带一个内容为 `*` 的 `.gitignore`）并写入 `config.yml`。如果本机默认的运行时不是仓库要求的版本，切换版本的部分会写进每条命令，这样在任何会话中都能正确运行。
4. *提问：* **graph 索引**（默认是；预计大小约为每个被索引的源文件 0.16 MB 和 0.6 MB）。仍出现在 `git status` 中的索引目录会加入仓库的 exclude 文件（`git rev-parse --git-path info/exclude`，所有 worktree 共用）；`.dev-kit/` 从不加入其中。
5. **Baseline：** 测试文件达到 500 个或以上时，先询问是现在运行测试（Recommended）还是**稍后测量**（baseline 为 `not-measured`；方便时运行 `dk:init baseline`）。否则运行一次测试和构建，输出保存到 `.dev-kit/baseline-test.log` 和 `.dev-kit/baseline-build.log`。*仅当为红色时提问：* **接受为已知 baseline**（Recommended）还是**停止**（先修复），写入 `.dev-kit/baseline.md`；此后只有该列表**之外**的测试失败才算失败（规则 B1）。如果测试**无法运行**（包还原、认证、缺少某个服务），它会先用仓库指定的运行时版本重试一次，然后询问是**现在修复**（Recommended：它会说明你需要做什么，之后重新运行 baseline）、以 `not-measured` 标记的 baseline 继续，还是停止。测试无法运行时，`dk:story-runner` 就无法测试先行。无人回答时它会继续；环境正常后重新运行 `dk:init baseline`。
6. **Standards：** 探查、起草、一个关于你自己的规则的问题、一次清单形式的读回（见下）。规格：[`skills/init/references/standards.md`](../../skills/init/references/standards.md)。
7. *可选问题：* **看板。** 这个仓库是否使用看板？否或稍后：不写入任何内容。是：选择 Azure DevOps 或 Jira Cloud，再确定是哪个看板（从 git remote 读出 org 和 project 由你确认，或任意一个 ticket 的链接），写入 `config.yml` 的 `ticket:`；然后检查登录状态，如未登录，则指导你现在或稍后在自己的终端里登录。已连接的仓库不再询问。步骤与 `dk:ticket` 相同：[`connect.md`](../../skills/ticket/references/connect.md)。
8. **报告** `.dev-kit/init-report.md`，并检查 `git status` 没有变化。

**Standards**（设计：[09](../en/09-init-and-standards.md)，英文）。规则只为 agent 在处理卡片时无法从代码中学到、或已被观察到会出错的内容而写；从不涉及命名、风格、文件放置位置或工具已经强制执行的内容。这是有两个问题的一轮流程：先问你自己的规则，再给出清单。
- **探查，不提问**（有索引时优先用 graph）：in-house 库（内部包、使用它们的文件数与使用框架控件的文件数对比、最近的文件用什么、组件列表）；新代码必须经过的路径（后端调用的封装、权限 key 表、配置读取入口），且 agent 有可能绕过它们；一起变化的改动，来自 `scripts/history_scan.py`（一起变化的文件、每当某个目录新增文件就会变化的文件）；linter、编译器和 CI 已经强制执行的内容；以及 `applies_to` 匹配的 kit 文件，并用命令查找每个条目的触发条件（命令表明不存在触发条件的条目不提供，放入 `standards.disable`）。
- **你自己的规则，一个开放问题：** 你希望这个仓库遵守的任何规则，不限于代码（提交的 author 和消息格式、分支、PR、语言、不能动的文件夹），一次回答可以写任意多条。agent 将每条起草为条目，与仓库对照（有多少处遵循、工具或相邻代码是否已覆盖、reviewer 如何检查），并在读回中以已勾选的行显示。“暂时没有”也是有效答案。
- **一次读回：** 一份清单，推荐条目已勾选（☑），其余未勾选（☐），每行有 ID、几个字的说明、证据，仓库条目还有 severity 和文件；按“你自己的规则”“代码中发现的”“来自 kit 的”“Do not flag”分组。`A` 按勾选写入；`B` 停止；Other 接受 `+ID`/`-ID`（ID 重复时用 `file#ID`）、用文字写的 Do-not-flag 行，或用你自己的话再加一条规则。headless 运行采用 `A`。
- **由你确认的建议：** 探查还会查找存放共享代码的文件夹（规则只写明去哪里找）、只在 PR 打开之后才给出结果的工具（扫描器、review 机器人），以及这个仓库的 PR 写法（模板；若有已登录的命令行工具可读取，则包括最近合并的 PR）。仓库能证明的条目默认勾选；仅仅是过往 PR 习惯的条目标记为 `habit`，不勾选。
- **Severity 和 Do not flag 由 agent 起草，不单独提问：** 数据被写错或契约被破坏时为 blocker，用户看到错误行为时为 major，其余为 minor；Do-not-flag 列表来自工具已强制执行的内容和保留的 kit 文件。
- **写入并检查：** 每个条目写入其所涉内容的主题文件，带 ID（主题字母加数字：`A` architecture、`C` coding、`U` ui、`O` ops…；仅用于 review 的检查用 `V`）；`scripts/check_standards.py` 检查这些文件，agent 修复直到输出 OK。
- **之后追加：** `dk:init standards <用文字写的规则>` 以同样方式新增一个条目，例如在 review 发现 agent 反复犯的错误之后。

**Kit standards**（在新 bug 上测量之前全部是 `experimental`）：`review/finding-quality`（始终开启）、`coding/review-basics`、`security/basics`（OWASP Top 10:2025、ASVS 5.0）、`testing/basics`、`ui/forms-and-actions`（WCAG 2.2）。

**`CONSTRAINTS.md` 与 standards 的区别。** 两者都是 setup 中的可选部分，但回答的是不同的问题：

| | Standards（`.dev-kit/standards/`） | `CONSTRAINTS.md` |
|---|---|---|
| 回答 | 这个仓库里的代码怎么写？ | 一个变更要达到多好才能发布？ |
| 内容 | agent 猜不到的 rule，按 topic 分组，带 ID（例如 “使用 in-house 控件”） | 数字，以及检查每个数字的命令（例如 “零类型错误：`tsc --noEmit`”、“变更行覆盖率 ≥ 80%”），始终适用的底线（不新增 `@ts-ignore`、stub、被跳过的测试、secret），以及商定的例外 |
| 使用时机 | 规划、编码和 review | `dk:pre-pr-check` 第 1 步：违反它的变更是 blocker |
| 目的 | 让代码契合仓库 | agent 不能悄悄降低标准来让检查变绿 |

没有 `CONSTRAINTS.md` 时，`dk:pre-pr-check` 仍会标出 diff 中新增的跳过、抑制、被删除的 assert 和被削弱的阈值。该文件为仓库尚未检查的维度增加数字门槛（覆盖率、类型错误、安全扫描、性能或可访问性预算）。它不属于 `dk:init`：需要时运行 `dk:init constraints`。它最多需要四个问题（哪些维度、阻止还是警告、目标数字还是“测量今天的值并保持”、可接受的最慢检查），可能还需要安装一个工具（总是先询问）。其收益尚未在 dev-kit lab 中测量。访谈来自 `constraint-driven-development` part（agent-skills）。

**输出：** `config.yml`、`.dev-kit/` 目录、你选择的 standards、init 报告和 graph 索引；`.dev-kit/CONSTRAINTS.md` 通过 `dk:init constraints` 生成。无需提交任何内容。

---

## 3.2 `dk:bug-fixer`

**使用场景：** bug 工单，包括性能 bug（某次改动之后变慢了）。

**步骤：**
1. **复现并找到根因。** 对于难的 bug 或性能 bug，读取 `systematic-debugging` 或 `diagnosing-bugs` part 并照做。随后 `scripts/history.py <file>` 会列出以前改过该文件的工单及其 spec 和报告，以便在修复前了解之前的决定或未完成的修复。当原因在于本机无法运行的东西（设备、浏览器或输入法、其他服务）时，复现只是它的一个模型：skill 会在报告的 **Reproduction** 表中列出它可能的行为方式（会产生该症状的，以及目前正常的），在修复前后逐一测试，并在给出 verdict 时说明尚未在真实环境中确认。
2. **列出使用该代码的地方**（`scripts/graph.py users`，包括模板），然后**写一个回归测试**，使其因正确的原因而失败 → 在根因处修复 → 测试变绿。
3. **运行检查命令。** 在 feature 分支上提交（若在基础分支上，先创建一个）；commit message 要写明根因。
4. **运行 `dk:pre-pr-check`。**

**输出：** 一个带测试的修复 commit、一份报告、pre-pr-check 的结果。

**不包含：** 单独的复现 subagent 或修复 subagent（旧版本有，lab 表明它们只会增加成本），也不使用 worktree。

```mermaid
flowchart LR
    A["Reproduce + root cause"] --> B["Red test"] --> C["Fix → green"] --> D["Checks + commit"] --> E["dk:pre-pr-check"]
```

**示例（示意）：** 工单“一个含 2 个促销的订单，其商品总额降为 0”。
- agent 发现有代码把所有促销的百分比相加，而规则是只取最高的那个促销。
- 它写了一个含两个促销（60% 和 50%）的测试（红），把代码改为 `max`，运行检查，并提交 “fix: promotions must not stack”。
- pre-pr-check：diff 很小，所以做 self-review 并写出报告。

---

## 3.3 `dk:story-runner`

**使用场景：** 功能/story 工单。

**步骤：**
1. **澄清。** 如果工单含糊不清，读取 `grilling` part，按轮次提问：当前能问的所有问题，编号，每个都附推荐答案。如果有新的业务术语，也读取 `domain-modeling` part。只有在没有人能回答时（headless 运行），它才自己选一个合理的方案，并标记为 assumption。
2. **写 spec** `.dev-kit/specs/<feature>.md`，按 `templates/spec.md`：目标、rule、接口、验收标准、范围之外，以及一个 **Decisions** 部分（问题、答案、谁决定，或 “assumption”）。
3. **测试先行地实现**（`test-driven-development` part），按验收标准中的行为逐个进行：写测试，运行并看到断言失败，写刚好够用的代码，看到通过，然后 commit。每个行为在报告的 **Test first** 表中占一行（测试、引用的失败信息、commit），由 `test_first.py` 在该 commit 之后立即写入，`check_report.py` 不接受缺少该表的报告。类型、迁移、翻译、配置和纯布局不需要单独的测试。工作拆分遵循 rule C1：修改已有代码之前，它会查找改过该文件的工单（`scripts/history.py`）和所有使用它的地方（`scripts/graph.py users`）。在编写新的组件、指令或辅助函数之前，它会先在仓库中（包括其他功能）查找是否已有同样作用的代码，并在报告的 **Shared code** 行写明复用了什么，或为什么需要自己写。
   - **小型工作：** 直接在 session 中执行这些循环，提交在 feature 分支上：若在基础分支上，第一次提交前先创建分支，因为 `<base>...HEAD` 为空时 pre-pr-check 没有可审查的内容。
   - **大型工作**（超过 3 个任务或涉及多个模块）：按顺序使用这些 part：`writing-plans` → `using-git-worktrees` → `subagent-driven-development`，在 SDD 自己的 finishing 步骤之前停下。第 4 步的 `dk:pre-pr-check` 在 worktree 中的 feature 分支上、合并之前运行；只有 GO 时 `finishing-a-development-branch` 才给出选项（合并、PR、保留分支）由你选择；无人回答时保留分支。
4. **实际使用界面**（当 diff 改动了界面时）：打开界面，用真实的指针和键盘完成验收标准中的每个操作，查看截图，并以测试先行的方式修复问题（`rules/ui-check.md`）。报告中有一行 **UI check**；diff 含界面文件时，`check_report.py` 不接受 "no screen changed"。无法打开时写明原因，并请你试用。
5. **运行 `dk:pre-pr-check`。**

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

**示例（示意）：** 工单“顾客在结账时输入折扣码”。
- grilling 会问：每个订单是一个码还是多个码，在税前还是税后扣除，以及无效的码显示什么。
- spec 把答案记录在 Decisions 中。
- 这是小型工作（1 个模块），所以在 session 中完成：每条 rule 一个测试，每个行为一个 commit；最后运行 pre-pr-check。

---

## 3.4 `dk:code-refactor`

**使用场景：** 技术债工单：拆分、合并或移动模块，且**不改变行为**。

**步骤：**
1. **确定新的接口。** 如果边界不清楚，读取 `codebase-design` part。
2. **先写 characterization test**，在公共接口上，针对每种输入固定当前行为。看起来像 bug 的行为也要固定：在报告中记为 “suspect bug”，并且在重构期间**不要修复**它。
3. **遵循 rule C1：** 小型工作在 session 内小步移动，每步之后检查，每步提交（在 feature 分支上；若在基础分支上则先创建）。大型工作则像 story-runner 那样使用 SDD 的 part。
4. **运行 `dk:pre-pr-check`。** review 会检查“没有行为变化”以及你确定的接口。

**为什么连看起来像 bug 的行为也要固定：** 在 lab 中，一张重构工单是通过在 300 个随机输入上比较前后行为来评分的。如果你在重构期间“顺手修个 bug”，行为就变了，reviewer 无法分辨哪部分是重构，哪部分是 bug 修复。

---

## 3.5 `dk:pre-pr-check`

**使用场景：** 分支完成，即将开 PR。其他三个 controller 会在结束时自动调用它；你也可以直接对一个由人写的分支调用它。

**Report-only 模式：** 如果请求里说“不要修改代码”，它不会修改 `.dev-kit/` 以外的任何文件，并跳过第 4 步；它仍会写报告，并在 NO-GO 时删除旧的 PR body。

**步骤：**
1. **立即运行检查命令**，并把输出保留为 Evidence。diff 为空（就在 base 分支上，或已合并）则停止：没有可 review 的内容，也没有 verdict。review 针对 HEAD；未提交的修改保持不动并在 report 中列出；此时 checks 是在这些修改上而非 HEAD 上运行的，所以在你提交之前 verdict 为 NO-GO；存在这些修改时，修复之前会先询问你。在 baseline 之外失败的测试会在 base 分支上运行一次：在那里也失败，就记为已知并在 report 中列出；在那里通过，则视为新的失败，如果该测试与你的修改无关，则会询问你。只由这一次运行（`.dev-kit/base-test-<sha>.log`）决定，不会反复重跑不稳定的测试；若某个“已知”测试在该日志中没有失败，你也没有接受它，`check_report.py` 会拒绝。新的失败、或无法运行的 check，本身就会让 verdict 成为 NO-GO。阅读 `git diff <base branch>...HEAD`，查找降低标准的迹象：新增被跳过的测试、添加了 `noqa`/`ts-ignore`、删除了 assert、降低了阈值。
2. **按 rule C2 选择 review 级别：**

   | 级别 | 何时 | 做什么 |
   |---|---|---|
   | Self-review | Diff ≤ 2 个文件且 < 50 行（用 `git diff --shortstat` 测量） | 读取 `code-review` part，自己应用它的两个轴；不启动 subagent |
   | 1 个 reviewer | 其他所有情况 | 1 个读取 `code-review` part 的通用 subagent |
   | 4 个 reviewer | 你要求，或 diff 涉及 auth/权限、secret、个人数据、migration、config/env | 并行：2 个 `code-review` reviewer（各负责一个轴）、`dk:security-auditor`、`dk:test-engineer` |

   每个 reviewer 都会收到 diff 范围、spec/issue 文本；有代码 graph 时，还会收到 diff 之外使用了被修改函数的文件列表（diff 不会显示它们，reviewer 会逐个打开）。返回 `file:line | blocker/major/minor | reason`。对超出此范围的 diff 做 self-review 会被 `check_report.py` 拒绝，除非是你要求的。
3. **把结果合并**成一张按 blocker/major/minor 分级的表。只要还有任何 blocker 未解决，或有 check 失败，就是 `Verdict: NO-GO`；否则是 `GO`。确定会导致某条验收标准未满足的问题就是 blocker，报告中会写明各项验收标准是否都已满足。
4. **如果有 blocker：** 读取 `receiving-code-review` part，用证据修复（或附理由反驳），每个修复单独提交，然后回到第 1 步。对 blocker、major 或失败 check 的修复，会再由一个 reviewer 阅读（范围：上次 review 的提交到 HEAD）。最多 2 轮；最后一次 review 发现的问题在报告中保持未解决，而不是在无人阅读的情况下修复。如果这类修复比 `Last review` 行的提交更新，`check_report.py` 会拒绝 GO。
5. **附带 findings 表出报告。** 在 GO 且不是 report-only 模式时，按 `pr` part 写入 `.dev-kit/reports/<name>.pr-body.md`（Summary / Evidence / Merge Danger），其中 Evidence 是第 1 步的输出。

**示例（示意）：** 一个“部分退款”分支涉及权限和个人数据，所以运行 4 个 reviewer。结果是 NO-GO，blocker 如下：
- 非员工角色仍然可以发起退款；
- 退款可以被重复多次；
- 舍入方向是向上而不是向下；
- 客户的 email 泄露到了 audit log 中。

同时附带一张 file:line 表和一份起草好的 PR 正文。

---

## 3.6 两个 persona agent

| Agent | 检查什么 | 来源 |
|---|---|---|
| `dk:security-auditor` | OWASP、secret、认证/授权、带 CVE 的依赖 | agent-skills |
| `dk:test-engineer` | 覆盖率、边界情况、错误路径；测试是否真正检查了正确的 rule | agent-skills |

只有当 pre-pr-check 选择 4 个 reviewer 的级别时，才会启动它们。一个 persona 不会调用另一个 persona。

---

## 3.7 `dk:brainstorm`

**适用于：** 你有一个想法但还没有清晰的卡片，想在写代码之前比较方案并确定设计。它不是 controller：不写代码、不提交 commit、不写 report。

**步骤：**
1. **查看想法涉及的范围**（文件、文档、最近的 commit；有代码 graph 时先看仓库地图）。跨越多个独立子系统的想法会被拆开，一次处理一个。
2. 用 `grilling` part **澄清**（有新术语时再加 `domain-modeling`）。
3. **提出 2–3 个方案**并说明取舍，推荐的方案排在最前；由你选择。
4. **逐节展示设计**，每一节确认后再进入下一节。
5. 按 `templates/spec.md` **写 spec** `.dev-kit/specs/<feature>.md`，`Status: draft`；选中的方案和被否决的方案写入 Decisions。
6. **自查** spec（占位符、矛盾、范围、歧义），然后由你审阅文件；批准后变为 `Status: agreed`，并建议运行 `dk:story-runner`。

`dk:story-runner` 直接使用已经 `agreed` 的 spec，跳到 rule C1。改编自 Superpowers 的 `brainstorming`（[UPSTREAM.md](../../UPSTREAM.md)）。

```mermaid
flowchart LR
    A["Context"] --> B["grilling"] --> C["2–3 approaches"] --> D["Design by section"] --> E["Spec (draft)"] --> F["Self-review + your review"] --> G["Status: agreed → dk:story-runner"]
```

---

## 3.8 `dk:ticket`

**适用于：** 你在 Jira Cloud 或 Azure DevOps 上有一个 ticket，想把它放进仓库作为 controller 的卡片，或者想一次拉取"我未关闭的 bug"。它不是 controller：只读取看板并写入 `.dev-kit/tickets/`；不做 triage、不改代码，现有的 skill 也不会因它而改变。

**步骤：**
1. **看板设置：** 完整链接直接拉取；之后如果 `.dev-kit/config.yml` 还没有 `ticket:` 部分，就按链接写入并告诉你。如果仓库尚未连接看板，而你给的是单独的 key 或筛选条件，它会先像 `dk:init ticket` 那样和你一起连接看板，不会自行猜测。
2. **凭据：** `scripts/ticket.py check`；Jira 使用你在自己终端里用 `ticket.py login jira` 保存的 API token，Azure DevOps 使用 `az login`（或 PAT）。 链接指向看板之外的图片不带 token 下载；不拦截内部地址（localhost、局域网）。
3. 按链接或 key **拉取**，或用根据你的话写出的 JQL / WIQL **查询**。每个 ticket 保留看板显示的内容：按真实表单顺序排列的各部分（会读取 Azure DevOps 的表单布局，因为各组织会自定义表单）、原位置的图片、链接（相关条目、PR、commit）、附件，以及按看板顺序的评论。story 下的 Task 或 Sub-task 会写进 story 的文件：在 story 内容之后有自己的一节，并附上 story 的子项。 如果你用文字说明 sprint 或团队，它会先查出看板上的准确名称（`ticket.py names`）；当筛选条件匹配的 ticket 多于已拉取的数量时，它会告诉你。ticket 按 Feature 或 Epic 分文件夹存放（`1100-checkout/1200/`；没有时放在 `no-feature/`），index 中每组一张表。`ticket.group: sprint` 按 sprint 分组，`none` 不分组。之前拉取过的 ticket 留在原处，因此 spec 和报告中的路径仍然有效。整个分组文件夹也可以作为 `dk:story-runner` 的卡片。
4. 按需**翻译**（`ticket.<lang>.md`，原文仍是准据；ticket 变化后译文会被标记为过期）。
5. **下一个 skill：** Bug → `dk:bug-fixer`，story → `dk:story-runner`（太简略时先 `dk:brainstorm`），技术债 → `dk:code-refactor`，其他情况会询问；`ticket.types` 可覆盖。单个 ticket 时，它会提议以该文件作为卡片直接运行。

```mermaid
flowchart LR
    A["Link / key / filter"] --> B["check credentials"] --> C["ticket.py fetch | query"] --> D[".dev-kit/tickets/GROUP/KEY/ticket.md"] --> E["translate? (optional)"] --> F["next: dk:bug-fixer | story-runner | ..."]
```
