<!-- i18n: source=docs/en/05-setup-and-usage.md source_commit=v1.37.0 review=machine -->
[English](../en/05-setup-and-usage.md) | [Tiếng Việt](../vi/05-setup-and-usage.md) | [简体中文](../zh-CN/05-setup-and-usage.md) | 日本語

> この翻訳は英語版より遅れる場合があります。正式な内容は英語版です: [05-setup-and-usage.md](../en/05-setup-and-usage.md)

# 5. セットアップと使い方

## 5.1 要件

| 項目 | 備考 |
|---|---|
| エージェント CLI | Claude Code がリファレンス CLI です（lab では 2.1.296 を使用）。Codex、Copilot CLI、Antigravity (`agy`)、OpenCode、omp も kit を読み込めます（5.2 節）。 |
| `git` | 必須 |
| リポジトリのチェックコマンド | `make check`、`npm test` など。`dk:init` が検出して記録します |
| `gh` | 任意。dev-kit 自身が PR を開くことはありません |
| Graphify | 任意。`uv` または `pipx` が必要です。`dk:init` が `scripts/graph.py check` で確認します。ない場合は確認したうえで、そのスクリプトでインストールし、既定でコードグラフを構築します |

## 5.2 インストール

dev-kit は Superpowers の方式に従います: **1 つの `skills/` セットと、CLI ごとに 1 つの manifest**。CLI 間で異なる部分は [`harness/`](../../harness/README.md) にあります。各 controller は **Harness** の段落で始まります。`${CLAUDE_PLUGIN_ROOT}` を置換しない CLI では、エージェントが kit ディレクトリを自分で見つけ（symlink を解決したうえで `SKILL.md` の 2 つ上）、その CLI 向けの注意事項を読みます。

**Claude Code**（リファレンス CLI）:

```bash
claude plugin marketplace add awesome-boilerplate-develop/dev-kit
claude plugin install dk@dev-kit
```

セッション内では、`/plugin marketplace add awesome-boilerplate-develop/dev-kit` のあと `/plugin install dk@dev-kit` を実行します。インストールせずにローカルのチェックアウトを試すには（たとえば kit を変更している間）: `claude --plugin-dir /path/to/dev-kit`。

読み込まれたかの確認: セッション内で、エージェントに `dk:` で始まる skill を一覧させます。7 つすべてが見えるはずです: `dk:init`、`dk:brainstorm`、`dk:ticket`、`dk:story-runner`、`dk:bug-fixer`、`dk:code-refactor`、`dk:pre-pr-check`。

**その他の CLI**（2026-10-14 に公開リポジトリからインストールして確認。詳細と注意点は `harness/` の各ファイルにあります）:

| CLI | インストールコマンド | 備考 |
|---|---|---|
| Codex 0.160.1 | `codex plugin marketplace add awesome-boilerplate-develop/dev-kit` のあと `codex plugin add dk@dev-kit` | Codex はバージョンごとにコピーをインストールします（[codex.md](../../harness/codex.md)） |
| Copilot CLI 1.0.89 | `copilot plugin marketplace add awesome-boilerplate-develop/dev-kit` のあと `copilot plugin install dk@dev-kit` | リポジトリやパスから直接インストールする方法も動作しますが、非推奨と報告されています（[copilot.md](../../harness/copilot.md)） |
| Antigravity 1.3.5 | `agy plugin install https://github.com/awesome-boilerplate-develop/dev-kit` | `agy` は `agents/` と `rules/*.md` の両方を登録します（[antigravity.md](../../harness/antigravity.md)） |
| omp 18.10.4 | `omp plugin marketplace add awesome-boilerplate-develop/dev-kit` のあと `omp plugin install dk@dev-kit` | omp は Claude Code plugin を読み込みます。2 つのレビューエージェントは名前付きの task エージェントとして現れます（[omp.md](../../harness/omp.md)） |
| OpenCode 1.18.35 | リポジトリを clone し、各 `skills/<name>` ディレクトリを `~/.config/opencode/skills/` にリンクする | `permission.external_directory` で kit ディレクトリの読み取りを許可してください（[opencode.md](../../harness/opencode.md)） |

非対応:
- **Gemini CLI:** 2026-06-18 以降、Google は無料枠と Google One のユーザーを Antigravity CLI に移行しました。
- **Cursor（1.2.3 で削除）:** `cursor-agent` にログインが必要なため、一度も検証できませんでした。
- **pi（現時点では見送り）:** pi 1.0.2 は kit をインストールして読み込みますが、pi のコアには subagent ツールがないため、すべてのレビューの役割をメインセッションで実行することになります。このモードは測定していません。

dev-kit の rule と lab の根拠は Claude で測定したものです。表の CLI では、kit が読み込まれることは確認済みです。レビュー品質は Codex での 1 回の backtest だけで、他の CLI は未測定です（[06](../en/06-evidence.md)、英語）。

## 5.3 すべてのプロジェクトにインストールするか、プロジェクトごとにインストールするか

| 方法 | 範囲 | 備考 |
|---|---|---|
| `claude --plugin-dir /path/to/dev-kit` | そのセッションのみ | ローカルのチェックアウトを読み込みます。設定には触れません。kit を変更している間に便利です |
| `claude plugin install dk@dev-kit` | 既定ではユーザー（全プロジェクト） | インストール結果は `scope: user` と報告されました（2026-10-14）。プロジェクト限定のオプションは未検証です ❓ |

おすすめ: ユーザー向けにインストールし、`dk:init` は実際に使うリポジトリでだけ実行してください。リポジトリで共有される `.claude/settings.json` では dev-kit を有効にしないでください。これは個人用の kit です（rule O1）。

## 5.4 他の plugin（Superpowers、code-review…）との併用

**名前の衝突はありません:**
- plugin の skill には必ず plugin 名が接頭辞として付きます（`superpowers:…`、`code-review:…`、`dk:…`）。
- dev-kit のサブ skill は `parts/` にあり、skill としては登録されません。

**他の plugin をオフにする必要はありません。** lab では、実際のグローバル設定（Superpowers と公式の `code-review` を含む 17 個の plugin）で 3 枚のカード（B1、S1、P2）を実行しました。
- **呼び出されたのは `dk:*` skill だけで**、品質は保たれました（欠陥 3/3、8/8、5/5）。
- **コストは単独の場合より約 15–50% 高く**なりました。有効な plugin ごとに、skill の説明と hook がコンテキストに加わるためです。

**知っておくと良いこと:**
- **そのテストでは skill を名前で呼び出しました**（`Use skill dk:…`）。「このバグを直して」のように一般的にしか言わないと、`SessionStart` hook（`using-superpowers`）によって Superpowers が skill の選択を取ることがあります。未測定です ❓。controller を名前で呼び出すのが安全な方法です。
- **コンテキストを節約するには**、そのプロジェクトで必要な plugin だけを有効にしてください。

## 5.5 スクリプトでグラフツールをインストールする

```bash
python3 /path/to/dev-kit/scripts/graph.py check      # is the pinned version installed?
python3 /path/to/dev-kit/scripts/graph.py install    # install it when it is missing
```

| ツール | 固定バージョン | インストール方法 |
|---|---|---|
| Graphify（PyPI の `graphifyy`） | 0.9.133 | `uv tool`。uv がなければ `pipx` にフォールバックする。専用フォルダー `~/.dev-kit/tools/graphify-0.9.133/` に置かれる（約 120 MB） |

**注意:**
- **すでにある graphify はそのまま残り**、使われません。kit は常に自分のコピーを呼び出します。
- **スクリプトは MCP サーバーもスキルも hook も登録しません**（`graphify install` を実行することはありません）。API キーも渡さないため、LLM には何も送られません。
- **1.18 以前からのアップグレード:** codegraph と code-review-graph は使われなくなりました。`/dk:init` を一度実行してください。`.codegraph/` または `.code-review-graph/` があれば、確認なしで Graphify をインストールし、新しいグラフを構築してから古いフォルダを削除します。
- **`dk:init` は、あなたに確認したうえでこのスクリプトを呼び出します。** 自分で実行することもできます。

## 5.6 グラフツールをインストールしない場合

**実行には影響しません:** どの controller も、すべてのステップをそのまま行います。off になるのは rule G1 だけです。
- エージェントは grep とファイル読み取りだけでコードを探します。
- `pre-pr-check` には、どのテストにも名前が出てこない変更済み関数の一覧がありません。

lab では SWE の Django タスク 17 件（Haiku）を測定しました。インデックスがある場合もない場合も 10/17 を解決し、コストは同じでした。変わったのは、エージェントが grep を使う頻度が約半分になったことだけです。コードを見つけること自体が難しい、大きなリポジトリや不慣れなリポジトリでは、効果がもっとはっきり出るかもしれません。これは未測定です ❓。

## 5.7 リポジトリでの初回

```text
/dk:init
```

Codex では `$dk:init` と入力します。各 CLI のコマンドは下の表にあります。1.14.0 以降、`dk:init` を開始できるのはあなただけです。エージェントは自分で開始できないので、言葉で頼むのではなくコマンドを入力してください。

エージェントはまずリポジトリを調べ、そのあと質問を 1 つずつ順番に行います: コマンドとベースブランチ、グラフのインデックス、テストを今実行するかあとで測るか（テストファイルが 500 以上の場合のみ）、baseline（red の場合のみ）、このリポジトリでのあなた自身のルール（種類は自由。例えばコミットの author。「なし」でもよい）、推奨項目にチェック済みの standards のチェックリスト 1 つ（スキャンがコードで見つけたもの、kit の提案、Do-not-flag のリスト。項目の追加や削除ができる）、最後にカンバンボードを使っているか（任意。Azure DevOps または Jira Cloud）。各質問は根拠と Recommended の答えを示します。"default"、"skip"、またはあなたの答えで返してください。`.dev-kit/` を作成します（git に無視され、コミットするものはありません）。あとで 1 つの部分をやり直すには `dk:init index`、`dk:init baseline`、`dk:init standards`、`dk:init ticket`（ボードの接続または変更）。ルールを 1 つ追加するには `dk:init standards <言葉で書いたルール>`。任意の品質基準には `dk:init constraints`。

**各 CLI での `dk:init` の始め方**（dev-kit 1.4.x、2026-10-15 に 1 つの非公開リポジトリで実行。必要なら最初のメッセージに「ベトナム語で質問と回答」などの言語指定を加える）:

| CLI | 最初のメッセージ | 対話セッションでの質問 | 1 ターン 1 コマンド（headless） |
|---|---|---|---|
| Claude Code | `/dk:init`（Claude Code には独自の `init` がある） | 1.4.x では未実行 | `claude -p … --resume <session>`: 1 ターンに 1 問、選択肢はテキスト（確認済み） |
| Codex | `$dk:init` | 1.4.x では未実行 | `codex exec` のあと `codex exec resume <id> "<回答>"`: 1 ターンに 1 問（確認済み）。`resume` は `-s` ではなく `-c sandbox_mode=…` を受け付ける |
| Copilot CLI | `/dk:init` | `ask_user` フォーム（確認済み） | `copilot -p` はすべての既定値を採用し、何も尋ねない（確認済み） |
| Antigravity | `/dk:init`、`agy -i` で起動 | 「Write-in…」行付きの `ask_question` フォーム（確認済み） | `agy -p` はフォームを自動スキップし、すべての既定値を採用する（確認済み） |
| OpenCode | `/init …`（skill に名前空間はない。`opencode run` ではこれで skill が読み込まれた） | 未実行 | `opencode run` のあと `opencode run -c "<回答>"`: 1 ターンに 1 問（確認済み）。先に `external_directory` で kit フォルダを許可する（[opencode.md](../../harness/opencode.md)） |
| omp | `/dk:init` | 1.4.x では未実行 | `omp -p` のあと `omp -p -c "<回答>"`: 1 ターンに 1 問（確認済み） |

実際に使うときは対話セッションで自分で答える。headless モードはスクリプトによる確認用。

## 5.8 日常の使い方

カードの種類に応じて controller を呼び出し、カードを貼り付けます。

```text
Use skill dk:bug-fixer for this card:
<card text / issue link>
```

| カードの種類 | Skill |
|---|---|
| 機能/ストーリー | `dk:story-runner` |
| バグ、パフォーマンスの問題 | `dk:bug-fixer` |
| 技術的負債、リファクタリング | `dk:code-refactor` |
| 完成したブランチ、PR 前のチェック | `dk:pre-pr-check` |
| 他の人のブランチを変更せずにチェックする | `dk:pre-pr-check`。「report only, do not change code」と言い添える |

**既定より深いレビューが必要なとき:** 「review with all 4 reviewers」とはっきり言ってください（rule C2）。

**確認する出力:**
- `.dev-kit/reports/<name>.md`: 何を行ったか、なぜか、実行したコマンドとその結果。
- `.dev-kit/reports/<name>.pr-body.md`: 下書きの PR 本文（GO のときのみ）。
- `.dev-kit/pr-findings.md`: スキャナーやレビューボットがあなたの PR で指摘した内容。修正の前に記録する。2 つ以上の PR で出たルールは standard として提案され、あなたの同意なしには書かれない。
- `.dev-kit/specs/`（story）: 特に **Decisions** セクションで、エージェントが何を決めたかを確認する。
- 現在のブランチ上のコミット。dev-kit は push せず、PR も開きません。

### Jira または Azure DevOps のチケット（`dk:ticket`）

`dk:ticket` にチケットのリンク（`https://<site>.atlassian.net/browse/PROJ-42`、`https://dev.azure.com/<org>/<project>/_workitems/edit/1234`）を渡すか、「自分の未解決のバグ」を頼みます。`.dev-kit/tickets/<group>/<KEY>/ticket.md` を書き、翻訳が必要か尋ね、次に実行する skill を示します（例: `/dk:story-runner .dev-kit/tickets/1100-checkout/1200/ticket.md`）。コントローラーは変わりません。このファイルがそのまま渡すカードです。

`dk:init` は最後の質問でボードを尋ねます。あとで接続や変更をするには `/dk:init ticket` を使います。スキップした場合も、チケットのリンクはすぐ使えます。キーだけ、または条件を渡した場合は、`dk:ticket` がまずあなたと一緒にボードを接続します。

サイトまたは organisation ごとに一度、自分のターミナルでサインインします（エージェントはトークンを見ません）：

| ボード | 方法 |
|---|---|
| Jira Cloud | `python3 <dev-kit>/scripts/ticket.py login jira --site <site>.atlassian.net`: メールアドレスと https://id.atlassian.com/manage-profile/security/api-tokens で作る API トークン。`~/.dev-kit/credentials.json`（モード 600）に保存されます。または `JIRA_EMAIL` と `JIRA_API_TOKEN` を設定 |
| Azure DevOps | `az login`（会社アカウントは `--tenant <tenant>` を付ける）。トークンは Azure CLI が自分で更新します。 az がすでに、この organisation に入れないアカウントでサインインしている場合は、次の PAT を使います。`az login` をやり直すと、マシン全体で使うアカウントが切り替わります。Azure CLI がない場合: `https://dev.azure.com/<org>/_usersSettings/tokens` で作るスコープ Work Items (Read) の PAT で `ticket.py login azure --org <org>`、または `AZURE_DEVOPS_EXT_PAT` |

同じサイトに 2 つのアカウントがある場合: ログイン時に `--profile <name>`、リポジトリの `.dev-kit/config.yml` に `ticket.profile: <name>`。`ticket.py check` でリポジトリがどのアカウントを使うか分かります。 プロジェクトが存在するかも確認します。

### 1 つの home から複数のリポジトリを扱う

1 つのセッションで複数のリポジトリを扱うには、**home**（`home.yml` のあるフォルダー）でエージェントを開き、カードを伝えます。単独のリポジトリには不要です。

| home の中身 | 内容 |
|---|---|
| `home.yml` | リポジトリの一覧、それぞれの担当、一緒に動かすもの（`templates/home.yml`） |
| `AGENTS.md` | 短い説明:「リポジトリは home.yml にある。dk の skill で作業する」 |
| `repos/` | 各リポジトリ。それぞれ自分の git と `.dev-kit/` を持つ |
| `.dev-kit/config.yml` | dev-kit のバージョンと、全リポジトリ共通のボード。チケットはここに取得し、リポジトリはカードを実装するときに選びます。別のボードを使うリポジトリは自分の設定に書きます |
| `.dev-kit/init-report.md` | `dk:init home` が見つけた内容と質問、その後に設定したリポジトリ |
| `.dev-kit/standards/` | 全リポジトリ共通のルール。形式は `templates/standard.md` |
| `.dev-kit/docs/` | リポジトリを一緒に動かす方法、システム全体に関する決定、リポジトリを間違えやすい作業（`which-repo.md`） |
| `.dev-kit/specs/` | 複数のリポジトリにまたがる spec |

以前のバージョンで作った home は最上位に `standards/`、`docs/`、`work/` を持ちますが、そのまま使えます。

**リポジトリの置き場所:** `repos/` の中が最適です。最上位には home のファイルだけが残り、ignore は 1 行で全リポジトリに効きます。リポジトリがフォルダー直下にある場合、`/dk:init home` は移動を勧め、同意したときだけ移動します。未コミットの変更と git worktree も一緒に移ります。そのままの場所でも同じように使えます。設定済みの home では「move the repos into repos/」と頼みます。

1. リポジトリを置いているフォルダーで `/dk:init home` を実行します。直下と、もう 1 階層下のフォルダーにあるリポジトリを見つけ、質問を 1 つずつ行い、上記のファイルを書きます。既存のファイルは上書きしません。さらに、このフォルダーを手元の git リポジトリにし、中のリポジトリを `.gitignore` に入れ、書いたファイルを最初に 1 回だけコミットします。リモートは追加せず、push もしません。リポジトリの設定によって home で変わった分は 2 回目のコミットに入り、その後の変更は自分でコミットします。home 自身の `.dev-kit/` もチケットを含めてこの git に入ります。リモートを追加する前に、`/.dev-kit/tickets/` を `.gitignore` に入れてください。フォルダーがすでに git リポジトリの場合は、足りない ignore 行だけを追加します。チャットの言語に関係なく、別の言語を指定しない限りファイルは英語で書きます。まだないリポジトリは git リンクを伝えると、手元の git のサインインを使って `repos/`、または既存のリポジトリの隣に clone します。git から取得した home では、`home.yml` にあるリポジトリの clone を提案します。別の場所にあるリポジトリはパスを伝え（`path:` には相対パス、絶対パス、`~` が使えます）、下の「home の外にあるリポジトリ」を参照してください。`templates/home.yml` をコピーして手で書くこともできます。この最初のコミットの前に、全リポジトリ共通のルール（コミットの作者、メッセージの形式、AI の行、PR）を尋ねます。ルールは home の `.dev-kit/standards/` に一度だけ保存し、このコミットもそれに従います。
2. 続いて、まだ `.dev-kit/` のないリポジトリをすべて順番に設定するかを尋ねます。途中で止めた場合は、もう一度 `/dk:init home` を実行すると残りから続けます。古い dev-kit で設定したリポジトリの更新も提案します。足りない設定だけを追加し、ルール、チケット、既知の失敗はそのまま残り、テストは実行しません。1 つだけ設定するとき（後から追加したリポジトリも同じ）は「use dk:init for the repo charts」と頼みます。新しいリポジトリや未設定のリポジトリがあれば、スキルが知らせます。リポジトリの設定では双方向にリンクします。リポジトリの `.dev-kit/config.yml` の `home:` が home を指し、home 側では `home.yml` にリポジトリが追加され（まだない場合）、`.dev-kit/init-report.md` に 1 行加わります。コマンド、base branch、baseline、そのリポジトリだけのルールはそこに残ります。全リポジトリの設定が終わると、どのリポジトリにも重複しているルールを home に移すことを提案します。
3. `python3 <dev-kit>/scripts/home.py check` は足りないものを、`home.py show` はリポジトリとその状態を一覧にします。
4. home で: `Use dk:story-runner for <card>, repo charts`。リポジトリ名がなければ、エージェントが 1 つ提案して尋ねます。

**home の外にあるリポジトリ:** できるだけリポジトリは home の中に置いてください。別の場所でも使えますが、許可が必要です。CLI が自由に作業できるのは起動したフォルダーの中だけなので、別の場所のリポジトリを編集する前に確認を求めるか、拒否します。それらのフォルダーを一度許可してください。Claude Code では、home の `.claude/settings.local.json` の `permissions.additionalDirectories` に絶対パスのリストを書くか（`/dk:init home` が表示します）、1 セッションだけなら `/add-dir <path>` を使います。絶対パスは自分のマシンでしか使えません。共有する home では相対パスを使い、`clone:` を加えてください。

その後の動き:
- **コードの場所:** 小さなカードは、リポジトリの checkout が空いていればそこにブランチを作ります。大きなカードや、checkout に作業途中のものがある場合は、そのリポジトリの git worktree を使います。リポジトリの設定に `worktree: always` と書くと、毎回 worktree を使います。
- **複数のリポジトリが必要な画面**（shell とそのマイクロフロントエンド）: `run:` は起動方法を書いたファイル、`run_with:` は一緒に動かすリポジトリを指定します。UI チェックは shell で画面を開き、このカードのコードが動いていることを示します。
- **`before_pr:`** のコマンド（スキャン、フルビルド）は成功する必要があり、失敗すると verdict は NO-GO です。
- **複数のリポジトリに関わるカード** は 1 リポジトリずつ進めます。残りの部分は返信に書かれます。

## 5.9 試用ログをつける

カードごとに、[`templates/dogfood-log.md`](../../templates/dogfood-log.md) のコピーに 1 行ずつ書きます。
- たどった経路（直接か SDD か、レビューの深さ）。
- やり直しが必要だったか。
- レビューが実際に何を捕捉したか。
- コスト。
- プロセスが邪魔になったか。

週末に、テンプレートの末尾にある 4 つの質問に答えてください。lab では「実際の人にとって役に立つか」を測定できないため、これが次の一手を決めるための主なデータになります。

## 5.10 うまくいかないとき

| 症状 | 確認すること |
|---|---|
| `dk:*` skill が表示されない | plugin は読み込まれているか（`--plugin-dir` または `/plugin`）。パスは正しいか |
| エージェントが controller に従わず `superpowers:…` を呼び出す | `dk:<controller>` を名前で呼び出す。それでも先取りされるなら、そのプロジェクトで Superpowers をオフにする（5.4） |
| controller が途中で止まる | transcript を添えて報告する。rule F1 があれば防げたはず |
| 普通の diff なのに 4 人のレビュアーが動く | diff が auth/シークレット/個人データ/config/マイグレーションに触れていないか確認する。触れていなければ、rule C2 の適用のバグ |
| レポートにチェックコマンドの出力がない | `.dev-kit/config.yml` のコマンドが間違っているか、ない: `dk:init` を再実行する |
