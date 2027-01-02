<!-- i18n: source=docs/en/05-setup-and-usage.md source_commit=v1.37.0 review=machine -->
[English](../en/05-setup-and-usage.md) | [Tiếng Việt](../vi/05-setup-and-usage.md) | 简体中文 | [日本語](../ja/05-setup-and-usage.md)

> 本译文可能滞后于英文版；以英文版为准：[05-setup-and-usage.md](../en/05-setup-and-usage.md)。

# 5. 安装与使用

## 5.1 要求

| 项目 | 说明 |
|---|---|
| Agent CLI | Claude Code 是参考 CLI（lab 使用 2.1.296）。Codex、Copilot CLI、Antigravity（`agy`）、OpenCode 和 omp 可以加载该 kit（5.2 节） |
| `git` | 必需 |
| 仓库的检查命令 | `make check`、`npm test`、…… `dk:init` 会检测并记录它 |
| `gh` | 可选；dev-kit 自己从不开 PR |
| Graphify | 可选，需要 `uv` 或 `pipx`。`dk:init` 用 `scripts/graph.py check` 检查；如果缺失，它会询问，然后用该脚本安装，并默认构建代码图 |

## 5.2 安装

dev-kit 沿用 Superpowers 的做法：**一套 `skills/`，每个 CLI 一个 manifest**。各 CLI 之间的差异放在 [`harness/`](../../harness/README.md) 中。每个 controller 都以一段 **Harness** 开头：在不替换 `${CLAUDE_PLUGIN_ROOT}` 的 CLI 上，agent 会自己找到 kit 目录（`SKILL.md` 往上两级，解析 symlink 之后），并读取针对其 CLI 的说明。

**Claude Code**（参考 CLI）：

```bash
claude plugin marketplace add awesome-boilerplate-develop/dev-kit
claude plugin install dk@dev-kit
```

在 session 中：`/plugin marketplace add awesome-boilerplate-develop/dev-kit`，然后 `/plugin install dk@dev-kit`。如果想在不安装的情况下试用本地 checkout（例如在修改 kit 的时候）：`claude --plugin-dir /path/to/dev-kit`。

检查是否已加载：在一个 session 中，让 agent 列出以 `dk:` 开头的 skill。你必须看到全部 7 个：`dk:init`、`dk:brainstorm`、`dk:ticket`、`dk:story-runner`、`dk:bug-fixer`、`dk:code-refactor`、`dk:pre-pr-check`。

**其他 CLI**（于 2026-10-14 从公开仓库安装；详情和注意事项见 `harness/` 下的各个文件）：

| CLI | 安装命令 | 说明 |
|---|---|---|
| Codex 0.160.1 | `codex plugin marketplace add awesome-boilerplate-develop/dev-kit` 然后 `codex plugin add dk@dev-kit` | Codex 按版本安装一份副本（[codex.md](../../harness/codex.md)） |
| Copilot CLI 1.0.89 | `copilot plugin marketplace add awesome-boilerplate-develop/dev-kit` 然后 `copilot plugin install dk@dev-kit` | 直接从仓库或路径安装仍然可用，但据报告已被标记为 deprecated（[copilot.md](../../harness/copilot.md)） |
| Antigravity 1.3.5 | `agy plugin install https://github.com/awesome-boilerplate-develop/dev-kit` | `agy` 同时注册 `agents/` 和 `rules/*.md`（[antigravity.md](../../harness/antigravity.md)） |
| omp 18.10.4 | `omp plugin marketplace add awesome-boilerplate-develop/dev-kit` 然后 `omp plugin install dk@dev-kit` | omp 读取 Claude Code plugin；两个 review agent 以具名的 task agent 出现（[omp.md](../../harness/omp.md)） |
| OpenCode 1.18.35 | 克隆该仓库，把每个 `skills/<name>` 目录链接到 `~/.config/opencode/skills/` | 通过 `permission.external_directory` 允许读取 kit 目录（[opencode.md](../../harness/opencode.md)） |

不支持：
- **Gemini CLI：** 自 2026-06-18 起，Google 已把免费层和 Google One 用户迁移到 Antigravity CLI。
- **Cursor（自 1.2.3 起移除）：** 从未验证，因为 `cursor-agent` 需要登录。
- **pi（暂时搁置）：** pi 1.0.2 可以安装并加载该 kit，但 pi 核心没有 subagent 工具，所以每个 review 角色都得在主 session 中运行；这种模式尚未测量。

dev-kit 的 rule 和 lab 证据都是在 Claude 上测量的。对于表中的 CLI，已验证能加载该 kit；review 质量只在 Codex 上做过一次 backtest，其他 CLI 均未测量（[06](../en/06-evidence.md)，英文）。

## 5.3 为所有项目安装，还是按项目安装

| 方式 | 范围 | 说明 |
|---|---|---|
| `claude --plugin-dir /path/to/dev-kit` | 仅该 session | 加载本地 checkout；不改动任何配置；适合在修改 kit 时使用 |
| `claude plugin install dk@dev-kit` | 默认为用户（所有项目） | 安装结果显示 `scope: user`（2026-10-14）；仅项目的选项未验证 ❓ |

建议：为你的用户安装，并且只在你使用它的仓库里运行 `dk:init`。不要在仓库共享的 `.claude/settings.json` 中启用 dev-kit：它是个人 kit（rule O1）。

## 5.4 与其他 plugin 一起使用（Superpowers、code-review……）

**没有名称冲突：**
- plugin 的 skill 总是带有 plugin 名称作为前缀（`superpowers:…`、`code-review:…`、`dk:…`）。
- dev-kit 的子 skill 放在 `parts/` 中，不注册为 skill。

**你不需要关掉其他 plugin。** lab 在真实的全局配置下运行了 3 张卡片（B1、S1、P2）：17 个 plugin，包括 Superpowers 和官方的 `code-review`。
- **只调用了 `dk:*` skill；** 质量保持不变（缺陷 3/3、8/8、5/5）。
- **成本比隔离环境高约 15–50%**，因为每个启用的 plugin 都会向上下文中添加 skill 描述和 hook。

**需要知道的：**
- **那次测试是按名称调用 skill 的**（`Use skill dk:…`）。如果你只是笼统地说（“fix this bug”），Superpowers 可能会通过它的 `SessionStart` hook（`using-superpowers`）赢得 skill 的选择。未测量 ❓。按名称调用 controller 是稳妥的做法。
- **为了节省上下文，** 在该项目中只启用你需要的 plugin。

## 5.5 用脚本安装 graph 工具

```bash
python3 /path/to/dev-kit/scripts/graph.py check      # is the pinned version installed?
python3 /path/to/dev-kit/scripts/graph.py install    # install it when it is missing
```

| 工具 | 固定版本 | 安装方式 |
|---|---|---|
| Graphify（PyPI 上的 `graphifyy`） | 0.9.133 | `uv tool`；如果没有 uv，则回退到 `pipx`。放在自己的文件夹 `~/.dev-kit/tools/graphify-0.9.133/`（约 120 MB） |

**说明：**
- **你已有的 graphify 不会动**，也不会被使用：kit 始终调用自己的那一份。
- **脚本不注册 MCP server、skill 或 hook**（它从不运行 `graphify install`），也不传递 API key，所以不会向 LLM 发送任何内容。
- **从 1.18 或更早版本升级：** 不再使用 codegraph 和 code-review-graph。运行一次 `/dk:init`；如果发现 `.codegraph/` 或 `.code-review-graph/`，它会直接安装 Graphify、构建新的图，然后删除旧文件夹，不再询问。
- **`dk:init` 在询问你之后会调用这个脚本。** 你也可以自己运行它。

## 5.6 如果不安装 graph 工具会怎样

**运行不受影响：** 每个 controller 仍然会做完它的所有步骤。只有 rule G1 是关闭的：
- agent 只用 grep 和读文件来查找代码；
- `pre-pr-check` 没有“没有任何测试提到名字的已修改函数”列表。

lab 测量了 17 个 SWE Django 任务（Haiku）：有索引和没有索引都解决了 10/17，成本相同。唯一的变化是 agent 使用 grep 的次数大约少了一半。在大型或不熟悉的仓库中，收益可能更明显，因为那里查找代码才是难点；这一点未测量 ❓。

## 5.7 第一次在一个仓库上使用

```text
/dk:init
```

在 Codex 上输入 `$dk:init`；下表列出了每个 CLI 的命令。自 1.14.0 起只有你能启动 `dk:init`：agent 无法自行启动它，所以请输入命令，而不是用文字让 agent 去做。

agent 会先探查仓库，然后依次一次问一个问题：命令和基础分支、graph 索引、现在运行测试还是稍后测量（仅在测试文件达到 500 个或以上时）、baseline（仅在它是红的时候）、你自己对这个仓库的规则（任何类型，例如提交的 author；“没有”也可以），一份推荐条目已勾选的 standards 清单（扫描在你的代码中找到的内容、kit 的建议、Do-not-flag 列表；你可以增减条目），最后是你是否使用看板（可选；Azure DevOps 或 Jira Cloud）。每个问题都会给出证据和一个 Recommended 答案；回复 "default"、"skip" 或你的答案即可。它会创建 `.dev-kit/`（被 git 忽略，无需提交）。之后要重做某一部分：`dk:init index`、`dk:init baseline`、`dk:init standards`、`dk:init ticket`（连接或更换看板）；新增一条规则：`dk:init standards <用文字写的规则>`；可选的质量门槛：`dk:init constraints`。

**在各个 CLI 上启动 `dk:init`**（dev-kit 1.4.x，2026-10-15 在一个私有仓库上的运行；如需要，可在第一条消息里加上"用越南语提问和回答"或你的语言）：

| CLI | 第一条消息 | 交互会话中的提问 | 每轮一条命令（headless） |
|---|---|---|---|
| Claude Code | `/dk:init`（Claude Code 有自己的 `init`） | 未用 1.4.x 运行 | `claude -p … --resume <session>`：每轮一个问题，选项以文字给出（已检查） |
| Codex | `$dk:init` | 未用 1.4.x 运行 | `codex exec`，然后 `codex exec resume <id> "<回答>"`：每轮一个问题（已检查）；`resume` 接受 `-c sandbox_mode=…`，不接受 `-s` |
| Copilot CLI | `/dk:init` | `ask_user` 表单（已检查） | `copilot -p` 采用所有默认值，不提问（已检查） |
| Antigravity | `/dk:init`，用 `agy -i` 启动 | 带 "Write-in…" 行的 `ask_question` 表单（已检查） | `agy -p` 自动跳过表单并采用所有默认值（已检查） |
| OpenCode | `/init …`（skill 没有命名空间；在 `opencode run` 中这会加载该 skill） | 未运行 | `opencode run`，然后 `opencode run -c "<回答>"`：每轮一个问题（已检查）；先在 `external_directory` 中允许 kit 目录（[opencode.md](../../harness/opencode.md)） |
| omp | `/dk:init` | 未用 1.4.x 运行 | `omp -p`，然后 `omp -p -c "<回答>"`：每轮一个问题（已检查） |

实际使用时，请运行交互会话并自己回答；headless 模式用于脚本化检查。

## 5.8 日常使用

按卡片类型调用 controller，并把卡片贴进去：

```text
Use skill dk:bug-fixer for this card:
<card text / issue link>
```

| 卡片类型 | Skill |
|---|---|
| 功能/story | `dk:story-runner` |
| Bug、性能问题 | `dk:bug-fixer` |
| 技术债、重构 | `dk:code-refactor` |
| 已完成的分支，PR 之前的检查 | `dk:pre-pr-check` |
| 在不修改的前提下检查别人的分支 | `dk:pre-pr-check`，并加上 “report only, do not change code” 这句话 |

**想要比默认更深入的 review：** 明确说 “review with all 4 reviewers”（rule C2）。

**要查看的输出：**
- `.dev-kit/reports/<name>.md`：做了什么、为什么、运行了哪些命令以及结果；
- `.dev-kit/reports/<name>.pr-body.md`：起草好的 PR 正文（仅在 GO 时）；
- `.dev-kit/pr-findings.md`：扫描器和 review 机器人在你的 PR 上报告的内容，每次修复前记录；在 2 个以上 PR 中出现的规则会作为 standard 建议给你，未经你同意不会写入；
- `.dev-kit/specs/`（story）：尤其是 **Decisions** 部分，看看 agent 敲定了什么；
- 当前分支上的 commit。dev-kit 不会 push，也不会开 PR。

### 来自 Jira 或 Azure DevOps 的 ticket（`dk:ticket`）

把 ticket 链接（`https://<site>.atlassian.net/browse/PROJ-42`、`https://dev.azure.com/<org>/<project>/_workitems/edit/1234`）交给 `dk:ticket`，或让它拉取“我未关闭的 bug”。它会写入 `.dev-kit/tickets/<group>/<KEY>/ticket.md`，询问是否需要翻译，并给出下一步要运行的 skill，例如 `/dk:story-runner .dev-kit/tickets/1100-checkout/1200/ticket.md`。controller 不变：这个文件就是你交给它们的 card。

`dk:init` 的最后一个问题会询问看板；之后可用 `/dk:init ticket` 连接或更换。如果你跳过了，ticket 链接仍可直接使用；而对单独的 key 或筛选条件，`dk:ticket` 会先和你一起连接看板。

每个站点或 organisation 只需登录一次，在你自己的终端里进行（agent 永远看不到 token）：

| 看板 | 方法 |
|---|---|
| Jira Cloud | `python3 <dev-kit>/scripts/ticket.py login jira --site <site>.atlassian.net`：邮箱和在 https://id.atlassian.com/manage-profile/security/api-tokens 创建的 API token，保存在 `~/.dev-kit/credentials.json`（权限 600）。或设置 `JIRA_EMAIL` 和 `JIRA_API_TOKEN` |
| Azure DevOps | `az login`（公司账号加 `--tenant <tenant>`）；Azure CLI 会自己刷新 token。 如果 az 已用无法访问该 organisation 的账号登录，请改用 PAT（见后）：重新运行 `az login` 会切换整台机器当前使用的账号。没有 Azure CLI 时：用在 `https://dev.azure.com/<org>/_usersSettings/tokens` 创建、权限为 Work Items (Read) 的 PAT 运行 `ticket.py login azure --org <org>`，或设置 `AZURE_DEVOPS_EXT_PAT` |

同一站点上有两个账号：登录时用 `--profile <name>`，并在仓库的 `.dev-kit/config.yml` 中写 `ticket.profile: <name>`。`ticket.py check` 会告诉你仓库用的是哪个账号。 它也会检查项目是否存在。

### 从一个 home 处理多个仓库

在一个会话中处理多个仓库：在 **home**（含有 `home.yml` 的文件夹）中打开 agent，然后说明卡片。单独的仓库不需要这些。

| home 中的内容 | 作用 |
|---|---|
| `home.yml` | 有哪些仓库、各自负责什么、哪些要一起运行（`templates/home.yml`） |
| `AGENTS.md` | 简短说明：“仓库列在 home.yml 中；使用 dk skill 工作” |
| `repos/` | 各个仓库，每个都有自己的 git 和 `.dev-kit/` |
| `.dev-kit/config.yml` | dev-kit 版本和所有仓库共用的看板。工单拉取到这里，实现卡片时才选择仓库。使用其他看板的仓库在自己的配置中写明 |
| `.dev-kit/init-report.md` | `dk:init home` 发现和询问的内容，以及之后设置的仓库 |
| `.dev-kit/standards/` | 所有仓库共用的规则，格式见 `templates/standard.md` |
| `.dev-kit/docs/` | 如何一起运行这些仓库，针对整个系统的决定，容易放错仓库的工作（`which-repo.md`） |
| `.dev-kit/specs/` | 涉及多个仓库的 spec |

旧版本创建的 home 在顶层有 `standards/`、`docs/` 和 `work/`；它们仍可使用。

**仓库放在哪里：** 最好放在 `repos/` 中。这样顶层只有 home 的文件，一行 ignore 就能覆盖所有仓库。如果仓库直接位于该文件夹中，`/dk:init home` 会建议把它们移过去，并且只在你同意后才移动；未提交的改动和 git worktree 会一起移动。留在原处的仓库同样可用。对于已设置好的 home：“move the repos into repos/”。

1. 在存放各仓库的文件夹中运行 `/dk:init home`。它会找出其中以及再下一层文件夹中的仓库，一次问一个问题，然后写入上述文件；不会覆盖任何文件。它还会把该文件夹变成你机器上的 git 仓库，把其中的仓库写入 `.gitignore`，并对刚写入的文件做一次初始 commit；没有 remote，不会 push，第二次 commit 保存设置各仓库时在 home 中产生的改动，之后的改动由你自己 commit。home 自己的 `.dev-kit/`（包括工单）也在这个 git 中；添加 remote 之前请把 `/.dev-kit/tickets/` 写入 `.gitignore`。如果文件夹已经是 git 仓库，它只补上缺少的 ignore 行。无论你用什么语言聊天，文件都用英文书写，除非你要求使用其他语言。还没有的仓库：给出 git 链接，它会用你已有的 git 登录把仓库 clone 到 `repos/`，或放在已有仓库旁边。如果 home 本身来自 git，它会提出 clone `home.yml` 中列出的仓库。仓库在别处时，把路径告诉它（`path:` 可以是相对路径、绝对路径或 `~`），并参阅下面的“home 之外的仓库”。你也可以复制 `templates/home.yml` 手动填写。在第一次提交之前，它会询问你对所有仓库的规则（提交作者、消息格式、AI 署名行、PR）；这些规则只在 home 的 `.dev-kit/standards/` 中保存一份，该提交也遵守它们。
2. 随后它会提议依次设置所有还没有 `.dev-kit/` 的仓库；中途停下时，再次运行 `/dk:init home` 即可继续剩余部分。它还会提议更新由旧版 dev-kit 设置的仓库：只补上缺少的设置，规则、工单和已知失败保持不变，也不运行测试。只设置一个仓库时（包括以后新增的仓库）：“use dk:init for the repo charts”。有新仓库或未设置的仓库时，各 skill 会提示你。设置一个仓库会建立双向关联：仓库 `.dev-kit/config.yml` 中的 `home:` 指向该 home；home 则在 `home.yml` 中加入该仓库（如果原来没有），并在 `.dev-kit/init-report.md` 中增加一行。命令、base branch、baseline 以及只属于该仓库的规则仍保存在那里。所有仓库设置完成后，它会建议把每个仓库都重复的规则移到 home。
3. `python3 <dev-kit>/scripts/home.py check` 列出缺少的内容；`home.py show` 列出各仓库及其状态。
4. 在 home 中：`Use dk:story-runner for <card>, repo charts`。如果没有写仓库名，agent 会提出一个并询问你。

**home 之外的仓库：** 尽可能把仓库放在 home 之内；放在别处也可以，但需要授权。CLI 只能在启动它的文件夹中自由工作，因此在编辑别处的仓库之前会询问或拒绝。请一次性允许这些文件夹。在 Claude Code 中：在 home 的 `.claude/settings.local.json` 里设置 `permissions.additionalDirectories`，值为绝对路径列表（`/dk:init home` 会替你打印出来），或用 `/add-dir <path>` 只对一个会话生效。绝对路径只适用于你的机器；共享的 home 请使用相对路径并加上 `clone:`。

之后会发生什么：
- **代码放在哪里：** 小卡片在仓库的 checkout 空闲时，直接在其中新建分支。大卡片，或 checkout 中有你未完成的工作时，会在该仓库中使用 git worktree。在仓库的配置中写 `worktree: always`，则每次都使用 worktree。
- **需要多个仓库的界面**（一个 shell 及其微前端）：`run:` 指定说明如何启动的文件，`run_with:` 列出要一起运行的仓库。UI 检查会在 shell 中打开界面，并证明它运行的是这张卡片的代码。
- **`before_pr:`** 中的命令（扫描、完整构建）必须通过，否则 verdict 为 NO-GO。
- **涉及多个仓库的卡片** 每次只做一个仓库；回复中会列出剩余部分。

## 5.9 记录试用日志

对每张卡片，在 [`templates/dogfood-log.md`](../../templates/dogfood-log.md) 的一份副本中写一行：
- 走的路径（直接做还是 SDD，review 的深度）；
- 是否需要返工；
- review 真正抓到了什么；
- 成本；
- 流程是否妨碍了工作。

在一周结束时，回答模板底部的 4 个问题。这是决定下一步的主要数据，因为 lab 无法测量“对真人是否有用”。

## 5.10 出问题时

| 症状 | 检查 |
|---|---|
| 没有出现 `dk:*` skill | plugin 是否已加载（`--plugin-dir` 或 `/plugin`）？路径是否正确？ |
| agent 调用 `superpowers:…` 而不是按 controller 执行 | 按名称调用 `dk:<controller>`；如果仍被抢占，就在该项目中关闭 Superpowers（5.4） |
| controller 中途停止 | 附上 transcript 报告；rule F1 本应防止这种情况 |
| 一个普通 diff 上运行了四个 reviewer | 检查 diff 是否涉及 auth/secret/个人数据/config/migration；如果没有，那就是应用 rule C2 时的 bug |
| 报告里没有检查命令的输出 | `.dev-kit/config.yml` 中的命令错误或缺失：重新运行 `dk:init` |
