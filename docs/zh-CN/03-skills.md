<!-- i18n: source=docs/en/03-skills.md source_commit=v1.11.0 review=machine -->
[English](../en/03-skills.md) | [Tiếng Việt](../vi/03-skills.md) | 简体中文 | [日本語](../ja/03-skills.md)

> 本译文可能滞后于英文版；以英文版为准：[03-skills.md](../en/03-skills.md)。

# 3. Skills

四个 controller 在各自的步骤之前，共享同样的行为块：

| 块 | 含义 |
|---|---|
| **Parts** | 只有当某个步骤提到某个 part 时才去读它；part 不是 skill |
| **Rules** | 应用 `rules/RULES.md` 中开启的 rule：F1、F2、C1、C2、G1、T1、S1、O1，pre-pr-check 中还有 R1（[04](../en/04-rules.md)，英文） |
| **Graph** | 如果仓库有 codegraph/CRG 索引，按 rule G1 使用；没有则跳过 |
| **Commands** | 如果存在 `.dev-kit/config.yml`，从中取检查命令和基础分支；否则使用 `make check` 或仓库的测试命令，以及 `main` |
| **Outputs** | 一切都写入 `.dev-kit/`（rule O1）；最后按 `templates/report.md` 出一份报告；严重程度使用 blocker/major/minor 分级（rule S1） |

下面的示例是**示意，并未运行**在你的仓库上。真实示例在 lab 中，见 [06](../en/06-evidence.md)（英文）。

---

## 3.1 `dk:init`

**使用场景：** 在一台机器或一个仓库上首次使用 dev-kit；重新检查设置；或重新运行其中一部分：`dk:init index`（例如在新的 worktree 中）、`dk:init baseline`、`dk:init standards [found|kit|own]`。

**原则：**
- **先探查，再按固定顺序一次问一个问题。** 每个问题都会显示 agent 发现了什么，然后给出字母选项：`A` 是推荐答案，标注 “(Recommended)” 并写全内容，`B`–`D` 是真正的备选，最后一行始终是 “Other”，供你自己输入答案（CLI 有选择工具时通过它提问，例如 Antigravity 的 `ask_question`、Copilot 的 `ask_user` 或 omp 的 `ask`；Antigravity 会自己加上用于自由输入的 “Write-in...” 一行）。等你回答后才问下一个。“default” 和 “skip” 始终可用。代码已经能回答的事，它不会问。
- 重新运行只会检查并补全缺失的部分；不会覆盖已有文件。
- 安装任何东西或修改仓库之外的任何内容，都要先询问。
- `.dev-kit/` 是个人的：它创建的任何内容都不会被提交，也从不修改 `.gitignore` 等被跟踪的文件。
- 它不包含任何 controller 逻辑。

**步骤与问题，按顺序：**
1. **Graph 工具：** 用 `scripts/install-graph-tools.sh --check` 检查。*仅在缺失时提问：* 是否安装？如果你拒绝，则继续，并写 “G1 off”。它绝不运行 `codegraph install` 或 `code-review-graph install`（这两个命令会注册 MCP、hook 和指令文件）。
2. **探查，不提问：** 命令、基础分支、技术栈、linter 已经强制执行的内容、`.dev-kit/` 下已被跟踪的文件、项目自己的 `GLOSSARY.md`、`docs/adr/`、`CONSTRAINTS.md`。
3. *提问：* **命令和基础分支**（确认或更正）。基础分支会与近期 PR 合并进去的分支对照，而不只看 `origin/HEAD`；两者不同时会作为选项提问，并附上提交日期和相差的提交数。然后它创建 `.dev-kit/`，放入内容为 `*` 的 `.gitignore`，并写入 `config.yml`。
4. *提问：* **graph 索引**（默认是；预期占用约为每个被索引文件 0.16 MB 和 0.6 MB，实测约 850 个文件为 136 MB 和 529 MB）。仍出现在 `git status` 中的索引文件夹（codegraph 会保留它自己的、可见的 `.gitignore`）会加入仓库的 exclude 文件（`git rev-parse --git-path info/exclude`，所有 worktree 共用）；`.dev-kit/` 从不加入该文件。
5. **Baseline：** 运行一次测试和构建，并把输出保存到 `.dev-kit/baseline-test.log` 和 `.dev-kit/baseline-build.log`，避免再跑一遍测试。*仅在红时提问：* **停止**（先修复）或**接受为已知 baseline**，写入 `.dev-kit/baseline.md`；此后只有在此列表**之外**的测试失败时，运行才算失败（rule B1）。如果测试**无法运行**（package restore、认证、缺少服务），它会说明这一点，并询问是停止，还是继续并在 `config.yml` 中将 baseline 标记为 `not-measured`；环境可用后重新运行 `dk:init baseline`。
6. **分三个阶段的 standards**（见下）。先是一个*提问：* **快速还是详细设置**：快速（Recommended）由 agent 自己采用每一行 Recommended，只问一次，并把要写入的全部内容读回一次，形式为清单：Recommended 的条目已勾选（☑），其余未勾选（☐）；你可以用 `+ID`/`-ID` 修改（ID 与其他文件重复时用 `file#ID`），或在每个 kit 文件一个的多选表单中修改，勾选某一条即切换它的状态；详细则逐组提问，包括你自己约定的循环和 `CONSTRAINTS.md` 问题。baseline 为红时两种模式都会问。规范：[`skills/init/references/quick-setup.md`](../../skills/init/references/quick-setup.md)；运行记录（英文）：[1.6.0](../en/06-evidence.md#quick-setup-and-not-offered-items-on-omp-dev-kit-160)、[1.7.0](../en/06-evidence.md#pre-ticked-checklist-and-tick-forms-on-omp-dev-kit-170)。
7. *提问：* **`CONSTRAINTS.md`**（可选，默认否）→ `.dev-kit/CONSTRAINTS.md`。如果项目自带，则跳过。该问题会说明这个文件能为你的仓库增加什么（见下文）。
8. **报告** `.dev-kit/init-report.md`，并检查 `git status` 没有变化。

**分三个阶段的 standards**（设计：[09](../en/09-init-and-standards.md)，英文，9.6 节）：扫描在你的代码中找到的内容、kit 建议的内容，然后是你自己添加的内容。只为 agent 无法知道、或已被观察到会出错的内容写 rule；绝不涉及命名或风格。
- **先探查：** linter 和编译器覆盖了什么；结构（层、数据如何获取、模块、对外暴露的契约、配置、权限 key），用 graph 查找；in-house 库（内部包、使用它们的文件数与使用框架控件的文件数对比、最近的文件用什么、它们的组件列表）；然后用 `scripts/history_scan.py` 查看 git 历史：经常一起修改的文件、每当某个文件夹新增文件时都会修改的文件、仓库不断新增的文件种类（每种的最新和最旧文件）、一年内没有改动的文件夹。少于 20 次提交的历史会被报告为太短，不提供任何结果。
- **每个问题一组，像 brainstorm 一样：** 先详细列出该组的清单（每个条目：要求什么、为什么、这个仓库在哪里遇到、附 agent 运行过的命令得出的计数；每个条目说明是否适用于该技术栈，因为 kit 文件是按 `applies_to` 提供的，与平台无关；kit 文件标明 `validated` 或 `experimental`），写成一条普通回复，而不是只出现在推理里；随后的选项会用几个字说明每个保留或关闭的条目是什么，只看表单就够选择；然后给出一行 **Recommended**，每一部分附一条理由。回答 “default” 即原样接受 Recommended，“skip” 什么都不采用，或者逐条回答。保留的内容都属于当前仓库；不再询问项目还是团队（目前一次只针对一个仓库）。像 “X 取代 Y” 这样没有使用证据的说法，会变成一个选择题。
- **第 1 阶段，在代码中找到的：**
  1. **Architecture：** 探查结果就是 standards 清单（按原则 0，kit 中没有 architecture 文件）；相邻代码已经体现出来的内容不会被推荐；
  2. 每个 in-house 库一组（旧版本是否仍允许使用，哪些框架控件仍然允许使用）；
  3. **旧做法和新做法：** 当做同一件事的两种做法并存时，给出全部文件中以及最近一年新增文件中各自的使用数；只有最近的文件明显使用新做法时才推荐它，否则由你选择。一年内没有改动的文件夹只会被询问，绝不会被推荐；
  4. **可照着写的范例文件：** 对仓库不断新增的某种文件，给出一个最近的文件供新文件参照；只有该种文件的最新和最旧文件在结构上不同才会提出（最多 5 种）；
  5. **需要一起做的变更**（“当 diff 涉及 X 时，……”：每新增一个文件就多一行的路由表、要加到每个语言文件里的 key、必须与另一个文件一致的版本锁定、不得手工修改的生成文件、需要回滚方案的 migration）：作者必须做第二处修改时是一条 rule，只需要看一眼时是仅用于 review 的检查；绝不是工具已经会报告的组合，也绝不是对某条 rule 的重述。
- **第 2 阶段，kit 的建议：** 每个含有适合该仓库的 Implement 条目的 kit 文件一组：`coding/review-basics`、`testing/basics`、`security/basics`、`ui/forms-and-actions`。
- **第 3 阶段，你自己的，循环进行：** 探查得出的其他建议加上自由文本，既包括写代码时的约定，也包括 reviewer 应该检查或不必理会的内容，然后每次回答后都再问一次，直到你回答没有。这个问题根据上下文构建，从不是空泛的“还有别的吗？”：刚加入了什么、已保留的 rule 覆盖了哪些方面、最多 3 个还没有任何 rule 涉及的方面及其依据（例如日期处理，附上所用库和文件数），以及一个点名这些方面的问题。
- **Severity 和 Do not flag 不单独提问：** 每个条目都带着它的 severity 显示（kit 条目沿用自己的；agent 为每条仓库 rule 提议一个，你可以修改），Do-not-flag 清单由 agent 根据 linter、编译器和 CI 已经强制执行的内容、kit 中的相应条目以及仓库中的噪音起草。保留的 rule 在写代码时使用（story-runner、bug-fixer、code-refactor），在 review 时按其 severity 检查（pre-pr-check），因此不会重复提问；`review/finding-quality` 始终开启。
- **读回一次，然后写入文件：** 全部内容按阶段分组读回给你确认，并写入各条目所针对内容对应的 topic 文件。写入后，`scripts/check_standards.py` 会检查这些文件（frontmatter 及 `id` 与路径是否一致、`applies_to` 的 glob 是否匹配已跟踪的文件、section 名称、ID：topic 的字母加一个数字（`A` architecture、`C` coding、`U` ui、`O` ops…；仅用于 review 的检查用 `V`）、不重复、Review 行提到的每个 ID 都有定义）；agent 会修正直到它输出 OK。
- **你用自己的话添加的内容会先确认：** agent 按将要写入的形式起草（触发条件、适用范围、只针对新代码还是也包括旧代码、例外、严重程度），对照代码检查（多少处遵循、多少处不遵循、冲突、工具或已保留的 rule 是否已覆盖、reviewer 能否检查），然后问“这是你的意思吗？”：按草稿、更窄、更宽，或你的修改。
- **不提供：** 命令显示其触发条件不存在的 kit 条目（没有服务器 handler 时的服务器端检查、没有 HTML、URL、WebView、shell 或 query 注入点时的注入检查、没有测试运行器时的 testing 条目）不会被提问；它会和命令及计数一起列在一行里，你可以通过 Other 把它加回来。触发条件需要读代码才能判断的条目（secret、个人数据、错误文本）始终会提问。
- 没有问题数量上限：循环在你回答没有时结束。headless 运行会采用每个 Recommended 行并结束循环。用 `dk:init standards found`、`dk:init standards kit` 或 `dk:init standards own` 重做其中一个阶段。

**Kit standards**（在新 bug 上测量之前全部是 `experimental`）：`review/finding-quality`（始终开启）、`coding/review-basics`、`security/basics`（OWASP Top 10:2025、ASVS 5.0）、`testing/basics`、`ui/forms-and-actions`（WCAG 2.2）。

**`CONSTRAINTS.md` 与 standards 的区别。** 两者都是 setup 中的可选部分，但回答的是不同的问题：

| | Standards（`.dev-kit/standards/`） | `CONSTRAINTS.md` |
|---|---|---|
| 回答 | 这个仓库里的代码怎么写？ | 一个变更要达到多好才能发布？ |
| 内容 | agent 猜不到的 rule，按 topic 分组，带 ID（例如 “使用 in-house 控件”） | 数字，以及检查每个数字的命令（例如 “零类型错误：`tsc --noEmit`”、“变更行覆盖率 ≥ 80%”），始终适用的底线（不新增 `@ts-ignore`、stub、被跳过的测试、secret），以及商定的例外 |
| 使用时机 | 规划、编码和 review | `dk:pre-pr-check` 第 1 步：违反它的变更是 blocker |
| 目的 | 让代码契合仓库 | agent 不能悄悄降低标准来让检查变绿 |

没有 `CONSTRAINTS.md` 时，`dk:pre-pr-check` 仍会标出 diff 中新增的跳过、抑制、被删除的 assert 和被削弱的阈值。该文件为仓库尚未检查的维度增加数字门槛（覆盖率、类型错误、安全扫描、性能或无障碍预算）。它最多多花四个问题（哪些维度、阻止还是警告、目标数字或 “今天测量并保持”、可接受的最慢检查），并且可能需要安装工具，这一点始终会先询问。它的收益尚未在 dev-kit lab 中测量，所以默认是否。该访谈来自 `constraint-driven-development` part（agent-skills）。

**输出：** `config.yml`、`.dev-kit/` 目录、你选择的 standards、init 报告，以及可选的 `.dev-kit/CONSTRAINTS.md` 和 graph 索引。无需提交任何内容。

---

## 3.2 `dk:bug-fixer`

**使用场景：** bug 工单，包括性能 bug（某次改动之后变慢了）。

**步骤：**
1. **复现并找到根因。** 对于难的 bug 或性能 bug，读取 `systematic-debugging` 或 `diagnosing-bugs` part 并照做。
2. **写一个回归测试**，使其因正确的原因而失败 → 在根因处修复 → 测试变绿。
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
3. **遵循 rule C1：**
   - **小型工作：** 直接在 session 中完成，测试先行，每个行为一个 commit，提交在 feature 分支上：若在基础分支上，第一次提交前先创建分支，因为 `<base>...HEAD` 为空时 pre-pr-check 没有可审查的内容。
   - **大型工作**（超过 3 个任务或涉及多个模块）：按顺序使用这些 part：`writing-plans` → `using-git-worktrees` → `subagent-driven-development`，在 SDD 自己的 finishing 步骤之前停下。第 4 步的 `dk:pre-pr-check` 在 worktree 中的 feature 分支上、合并之前运行；只有 GO 时 `finishing-a-development-branch` 才给出选项（合并、PR、保留分支）由你选择；无人回答时保留分支。
4. **运行 `dk:pre-pr-check`。**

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
1. **立即运行检查命令**，并把输出保留为 Evidence。diff 为空（就在 base 分支上，或已合并）则停止：没有可 review 的内容，也没有 verdict。review 针对 HEAD；未提交的修改保持不动并在 report 中列出；此时 checks 是在这些修改上而非 HEAD 上运行的，所以在你提交之前 verdict 为 NO-GO；存在这些修改时，修复之前会先询问你。在 baseline 之外失败、或无法运行的 check，本身就会让 verdict 成为 NO-GO。阅读 `git diff <base branch>...HEAD`，查找降低标准的迹象：新增被跳过的测试、添加了 `noqa`/`ts-ignore`、删除了 assert、降低了阈值。
2. **按 rule C2 选择 review 级别：**

   | 级别 | 何时 | 做什么 |
   |---|---|---|
   | Self-review | Diff ≤ 2 个文件且 < 50 行（用 `git diff --shortstat` 测量） | 读取 `code-review` part，自己应用它的两个轴；不启动 subagent |
   | 1 个 reviewer | 其他所有情况 | 1 个读取 `code-review` part 的通用 subagent |
   | 4 个 reviewer | 你要求，或 diff 涉及 auth/权限、secret、个人数据、migration、config/env | 并行：2 个 `code-review` reviewer（各负责一个轴）、`dk:security-auditor`、`dk:test-engineer` |

   每个 reviewer 都会收到 diff 范围和 spec/issue 文本，并返回 `file:line | blocker/major/minor | reason`。
3. **把结果合并**成一张按 blocker/major/minor 分级的表。只要还有任何 blocker 未解决，或有 check 失败，就是 `Verdict: NO-GO`；否则是 `GO`。
4. **如果有 blocker：** 读取 `receiving-code-review` part，用证据修复（或附理由反驳），每个修复单独提交，然后回到第 1 步。最多 2 轮。
5. **附带 findings 表出报告。** 在 GO 且不是 report-only 模式时，按 `pr` part 写入 `.dev-kit/reports/pr-body.md`（Summary / Evidence / Merge Danger），其中 Evidence 是第 1 步的输出。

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
1. **查看想法涉及的范围**（文件、文档、最近的 commit）。跨越多个独立子系统的想法会被拆开，一次处理一个。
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
1. **看板设置：** 完整链接直接拉取；之后如果 `.dev-kit/config.yml` 还没有 `ticket:` 部分，就按链接写入并告诉你。
2. **凭据：** `scripts/ticket.py check`；Jira 使用你在自己终端里用 `ticket.py login jira` 保存的 API token，Azure DevOps 使用 `az login`（或 PAT）。 链接指向看板之外的图片不带 token 下载；不拦截内部地址（localhost、局域网）。
3. 按链接或 key **拉取**，或用根据你的话写出的 JQL / WIQL **查询**。每个 ticket 保留看板显示的内容：按真实表单顺序排列的各部分（会读取 Azure DevOps 的表单布局，因为各组织会自定义表单）、原位置的图片、链接（相关条目、PR、commit）、附件，以及按看板顺序的评论。story 下的 Task 或 Sub-task 会写进 story 的文件：在 story 内容之后有自己的一节，并附上 story 的子项。
4. 按需**翻译**（`ticket.<lang>.md`，原文仍是准据；ticket 变化后译文会被标记为过期）。
5. **下一个 skill：** Bug → `dk:bug-fixer`，story → `dk:story-runner`（太简略时先 `dk:brainstorm`），技术债 → `dk:code-refactor`，其他情况会询问；`ticket.types` 可覆盖。单个 ticket 时，它会提议以该文件作为卡片直接运行。

```mermaid
flowchart LR
    A["Link / key / filter"] --> B["check credentials"] --> C["ticket.py fetch | query"] --> D[".dev-kit/tickets/KEY/ticket.md"] --> E["translate? (optional)"] --> F["next: dk:bug-fixer | story-runner | ..."]
```
