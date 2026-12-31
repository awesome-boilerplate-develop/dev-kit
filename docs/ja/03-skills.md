<!-- i18n: source=docs/en/03-skills.md source_commit=v1.35.0 review=machine -->
[English](../en/03-skills.md) | [Tiếng Việt](../vi/03-skills.md) | [简体中文](../zh-CN/03-skills.md) | 日本語

> この翻訳は英語版より遅れる場合があります。正式な内容は英語版です: [03-skills.md](../en/03-skills.md)

# 3. Skills

4 つの controller は、それぞれ固有のステップの前に、共通の動作ブロックを持っています。

| ブロック | 意味 |
|---|---|
| **Parts** | ステップで言及されたときだけ part を読む。part は skill ではない |
| **Rules** | `rules/RULES.md` で on になっている rule を適用する: F1、F2、C1、C2、B1、G1、T1、S1、O1、H1（複数リポジトリの home があるときのみ）、pre-pr-check では R1（[04](../en/04-rules.md)、英語） |
| **Graph** | リポジトリにコードグラフがあれば rule G1 に従って使い、なければ省略する |
| **Commands** | `.dev-kit/config.yml` があればそこからチェックコマンドとベースブランチを取る。なければリポジトリの既定ブランチ（`origin/HEAD`、なければ `main`）とテストコマンドを使い、どちらかが見つからなければ「`/dk:init` を実行」と伝えて止まる |
| **Outputs** | すべて `.dev-kit/` に書く（rule O1）。`templates/report.md` に沿ったレポートで終える。重大度は blocker/major/minor の尺度を使う（rule S1） |

以下の例は**説明用で、実行はされていません**。実際の例は lab にあります。[06](../en/06-evidence.md)（英語）を参照してください。

---

## 3.1 `dk:init`

**起動できるのはユーザーだけ**（1.14.0 から）: `/dk:init`（Codex では `$dk:init`）と入力する。`.dev-kit/` を書き、テスト全体を実行し、ツールをインストールすることもあるため、エージェントや他のスキルは自分から起動しない（`disable-model-invocation`、Codex では `allow_implicit_invocation: false`）。必要なコントローラーは実行するよう伝える。

**使う場面:** マシンまたはリポジトリで初めて dev-kit を使うとき。セットアップを再確認するとき。または 1 つの部分だけやり直すとき: `dk:init index`（例えば新しい worktree で）、`dk:init baseline`、`dk:init standards`、`dk:init standards <言葉で書いたルール>`（項目を 1 つ追加）、`dk:init ticket`（カンバンボードの接続または変更）、`dk:init constraints`。

**原則:**
- **まず調べ、それから質問を 1 つずつ。** 各質問はエージェントが見つけたものを示し、そのあと文字付きの選択肢を出します: `A` は推奨の答えで内容を省略せずに書き、最後の行は自分の答えを書くための "Other" です（CLI に選択ツールがあればそれを使う。Antigravity の `ask_question`、Copilot の `ask_user`、omp の `ask` など）。"default" と "skip" はいつでも使えます。コードがすでに答えていることは尋ねません。
- 再実行は確認と不足分の補充だけで、既存のファイルは上書きしません。
- 何かをインストールする、またはリポジトリの外を変更するときは、必ず先に尋ねます。
- `.dev-kit/` は個人用です: 作成したものは何もコミットされず、`.gitignore` などの追跡対象ファイルを編集することもありません。

**ステップと質問（順番どおり）**（フル実行での質問は最大 6 つ: コマンド、インデックス、大きなテストスイート、red の baseline、standards の読み返し、カンバンボードを使うか。最後に「はい」と答えると最大 3 つ増える）:
1. **グラフツール:** `scripts/graph.py check` で確認する。*Graphify がない場合のみ質問:* インストールするか。断ると "G1 off" のまま続ける。Graphify 自身の `install` や `hook` コマンドは決して実行しない（スキル、フック、指示ファイルを登録するため）。
2. **調査のみ、質問なし:** コマンド、ベースブランチ、スタック、linter がすでに強制しているもの、すでに `.dev-kit/` の下で追跡されているファイル、プロジェクト自身の `GLOSSARY.md`、`docs/adr/`、`CONSTRAINTS.md`。
3. *質問:* **コマンドとベースブランチ**（確認または修正）。ベースブランチは `origin/HEAD` だけでなく、最近のプルリクエストのマージ先とも照合する。食い違う場合は日付とコミット数を添えて選択肢として尋ねる。そのあと `*` を含む `.gitignore` 付きで `.dev-kit/` を作成し、`config.yml` を書く。
4. *質問:* **グラフのインデックス**（既定は yes。想定サイズはインデックス対象のソースファイル 1 つあたり約 0.16 MB と 0.6 MB）。`git status` にまだ表示されるインデックスのフォルダーはリポジトリの exclude ファイル（`git rev-parse --git-path info/exclude`、すべての worktree で共有）に追加する。`.dev-kit/` は決してそこに追加しない。
5. **Baseline:** テストファイルが 500 以上あるときは、まずテストを今実行するか（Recommended）、**あとで測る**か（baseline は `not-measured`。都合のよいときに `dk:init baseline` を実行）を尋ねる。それ以外はテストとビルドを 1 回実行し、出力を `.dev-kit/baseline-test.log` と `.dev-kit/baseline-build.log` に保存する。*red の場合のみ質問:* **既知の baseline として受け入れる**（Recommended）か、**中止**（先に直す）するか。受け入れると `.dev-kit/baseline.md` に書き、以後はそのリストの**外**のテストが失敗したときだけ失敗とする（ルール B1）。テストを**実行できなかった**場合（パッケージの復元、認証、サービスの不足）は、リポジトリが指定するランタイムのバージョンで 1 回だけ再試行し、それでも動かなければ、**今直す**（Recommended。必要な作業を示し、そのあと baseline を再実行する）か、baseline を `not-measured` として続けるか、中止するかを尋ねる。テストが動かないと `dk:story-runner` はテストを先に書いて進められない。答える人がいないときは続行する。環境が動くようになったら `dk:init baseline` を再実行する。
6. **Standards:** 調査、下書き、あなた自身のルールについての質問 1 つ、チェックリスト形式の読み返し 1 回（下記）。仕様: [`skills/init/references/standards.md`](../../skills/init/references/standards.md)。
7. *質問（任意）:* **カンバンボード。** このリポジトリで使っているか。いいえ、またはあとで: 何も書かない。はい: Azure DevOps か Jira Cloud か、次にどのボードか（git remote から読んだ org と project をあなたが確認するか、任意のチケット 1 件のリンク）を尋ね、`config.yml` の `ticket:` に書く。その後サインインを確認し、まだなら自分のターミナルで行う手順を案内する（今またはあとで）。接続済みのリポジトリでは質問しない。手順は `dk:ticket` と同じ: [`connect.md`](../../skills/ticket/references/connect.md)。
8. **レポート** `.dev-kit/init-report.md` と、`git status` が変わっていないことの確認。

**Standards**（設計: [09](../en/09-init-and-standards.md)、英語）。ルールは、エージェントがカードの作業中にコードから学べないこと、または間違えるのが観察されたことについてだけ書く。命名、スタイル、ファイルの置き場所、ツールがすでに強制していることは書かない。質問 2 つの 1 回の流れ: あなた自身のルール、次にチェックリスト。
- **調査、質問なし**（インデックスがあればグラフを優先）: 社内ライブラリ（社内パッケージ、フレームワークのコントロールと比べて何ファイルが使っているか、最近のファイルが何を使っているか、コンポーネント一覧）。新しいコードが必ず通るべき経路（バックエンド呼び出しのラッパー、権限キーの表、設定の読み出し）のうち、エージェントが迂回しかねないもの。一緒に変わる変更（`scripts/history_scan.py` による: 一緒に変わるファイル、フォルダーにファイルが追加されるたびに変わるファイル）。linter、コンパイラ、CI がすでに強制しているもの。`applies_to` が合う kit ファイルと、各項目のトリガーのコマンドによる確認（トリガーがないと示された項目は提示せず `standards.disable` に入れる）。
- **あなた自身のルール、自由回答の質問 1 つ:** このリポジトリに求めるルールなら何でもよく、コードに限らない（コミットの author とメッセージの形式、ブランチ、PR、言語、触ってはいけないフォルダー）。1 つの回答にいくつ書いてもよい。エージェントは各ルールを項目として下書きし、リポジトリと照合し（従っている箇所の数、ツールや周囲のコードですでにカバーされているか、レビュアーがどう確認できるか）、読み返しでチェック済みの行として示す。「今はない」も有効な回答。
- **読み返しは 1 回:** 推奨項目にチェックが入り（☑）それ以外は空（☐）のチェックリスト。各行に ID、短い説明、根拠、リポジトリの項目なら severity とファイル。あなた自身のルール、コードで見つけたもの、kit から、Do not flag の順にまとめる。`A` はチェックどおりに書き、`B` は中止。Other は `+ID`/`-ID`（ID が重なるときは `file#ID`）、言葉で書いた Do-not-flag 行、またはあなた自身の言葉での追加のルールを受け付ける。headless 実行では `A` を採用する。
- **確認してもらう提案:** 調査では、共有コードのあるフォルダー（ルールには探す場所だけを書く）、PR を開いた後にしか結果を出さないツール（スキャナー、レビューボット）、このリポジトリでの PR の書き方（テンプレート、サインイン済みのコマンドラインツールで読める場合は最近マージされた PR）も調べる。リポジトリが証明するものはチェック済みで、過去の PR の習慣にすぎないものは `habit` と記し、チェックしない。
- **Severity と Do not flag は下書きされ、別に質問されない:** データが誤って書かれる、または契約が壊れるときは blocker、ユーザーに誤った動作が見えるときは major、それ以外は minor。Do-not-flag のリストはツールが強制しているものと残した kit ファイルから作る。
- **書き込みと確認:** 各項目は内容に対応するトピックのファイルに、ID（トピックの文字と番号: `A` architecture、`C` coding、`U` ui、`O` ops…。レビュー専用のチェックは `V`）付きで書く。`scripts/check_standards.py` がファイルを確認し、OK が出るまでエージェントが直す。
- **あとからの追加:** `dk:init standards <言葉で書いたルール>` で同じ方法で項目を 1 つ追加できる。例えば、エージェントが繰り返し間違えることをレビューで見つけたとき。

**Kit の standards**（新しいバグで測定するまですべて `experimental`）: `review/finding-quality`（常にオン）、`coding/review-basics`、`security/basics`（OWASP Top 10:2025、ASVS 5.0）、`testing/basics`、`ui/forms-and-actions`（WCAG 2.2）。

**`CONSTRAINTS.md` と standards の違い。** どちらもセットアップの任意の部分ですが、答える問いが異なります:

| | Standards（`.dev-kit/standards/`） | `CONSTRAINTS.md` |
|---|---|---|
| 答える問い | このリポジトリではコードをどう書くか? | 変更はリリース前にどれだけ良くなければならないか? |
| 内容 | エージェントが推測できない rule。トピックごとで ID 付き（例: 「社内コントロールを使う」） | 各項目を検査するコマンド付きの数値（例: 「型エラーゼロ: `tsc --noEmit`」、「変更行のカバレッジ ≥ 80%」）、常に適用される下限（新しい `@ts-ignore`、stub、スキップされたテスト、secrets を入れない）、合意済みの例外 |
| 使われる場面 | 計画、コーディング、レビュー | `dk:pre-pr-check` のステップ 1: これを破る変更は blocker になる |
| 目的 | リポジトリに合うコード | エージェントが green にするために基準をこっそり下げられないようにする |

`CONSTRAINTS.md` がなくても、`dk:pre-pr-check` は差分内の新しいスキップ、抑制、削除された assert、緩められたしきい値を指摘します。このファイルが加えるのは、リポジトリがまだチェックしていない項目（カバレッジ、型エラー、セキュリティスキャン、パフォーマンスやアクセシビリティの予算）の数値ゲートです。`dk:init` には含まれません: 必要なときに `dk:init constraints` を実行します。質問は最大 4 つ（どの項目か、ブロックか警告か、目標値か「今日の値を測って維持」か、許容できる最も遅いチェック）で、ツールのインストールが必要になることもあります（常に先に尋ねます）。効果は dev-kit の lab では測定されていません。インタビューは `constraint-driven-development` part（agent-skills）から来ています。

**出力:** `config.yml`、`.dev-kit/` ディレクトリ、あなたが選んだ standards、init のレポート、グラフのインデックス。`.dev-kit/CONSTRAINTS.md` は `dk:init constraints` で作る。コミットするものはありません。

---

## 3.2 `dk:bug-fixer`

**使う場面:** バグのチケット（パフォーマンスのバグ、つまり変更後に遅くなったものを含む）。

**ステップ:**
1. **再現し、根本原因を見つける。** 難しいバグやパフォーマンスのバグでは、`systematic-debugging` または `diagnosing-bugs` part を読んで従う。続いて `scripts/history.py <file>` で、そのファイルを過去に変更したチケットと、その仕様やレポートを確認し、以前の決定や不完全な修正を把握してから直す。原因がこのマシンで実行できないもの（デバイス、ブラウザーや入力方式、別のサービス）にあるとき、再現はそのモデルにすぎない。ありうる動作（症状を起こすものと、現在正しく動くもの）をレポートの **Reproduction** 表に挙げ、修正の前後でそれぞれをテストし、実物では未確認であることを verdict と一緒に伝える。
2. **変更するコードの利用箇所を一覧にする**（`scripts/graph.py users`、テンプレートを含む）。続いて**回帰テストを書く。** 正しい理由で失敗すること → 根本原因を修正する → テストが green になる。
3. **チェックコマンドを実行する。** feature ブランチにコミットする（ベースブランチ上なら先にブランチを作る）。メッセージには根本原因を書く。
4. **`dk:pre-pr-check` を実行する。**

**出力:** 修正のコミットとそのテスト、レポート、pre-pr-check の結果。

**含まないもの:** 再現専用の subagent や修正専用の subagent（古いバージョンにはありましたが、lab でコストが増えるだけと分かりました）。また worktree も使いません。

```mermaid
flowchart LR
    A["Reproduce + root cause"] --> B["Red test"] --> C["Fix → green"] --> D["Checks + commit"] --> E["dk:pre-pr-check"]
```

**例（説明用）:** チケット「プロモーションが 2 つ付いた注文で、商品の合計が 0 になる」。
- エージェントは、すべてのプロモーションの割合を合計しているコードを見つける。しかし本来の仕様は、最も高いプロモーションだけを採用することである。
- 60% と 50% の 2 つのプロモーションでテストを書き（red）、コードを `max` に変更し、チェックを実行して、「fix: promotions must not stack」でコミットする。
- pre-pr-check: diff が小さいので self-review を行い、レポートを書く。

---

## 3.3 `dk:story-runner`

**使う場面:** 機能/ストーリーのチケット。

**ステップ:**
1. **明確化する。** チケットが曖昧なら、`grilling` part を読み、ラウンドごとに質問する: 今聞ける質問をすべて番号付きで、それぞれ推奨回答を添えて。新しい業務用語があれば、`domain-modeling` part も読む。誰も答えられない場合（headless の実行）にだけ、妥当な選択肢を自分で選び、前提（assumption）として記録する。
2. **spec を書く** `.dev-kit/specs/<feature>.md`、`templates/spec.md` に沿って: 目的、rule、インターフェース、受け入れ基準、スコープ外、そして **Decisions** セクション（質問、回答、決めた人または「assumption」）。
3. **テストを先に書いて実装する**（`test-driven-development` part）。受け入れ基準の振る舞いを 1 つずつ: テストを書き、実行してアサーションの失敗を確認し、必要最小限のコードを書き、成功を確認してコミットする。振る舞いごとにレポートの **Test first** 表に 1 行（テスト、失敗の引用、コミット）をコミット直後に `test_first.py` で書き、`check_report.py` はこの表のないレポートを通さない。型、マイグレーション、翻訳、設定、純粋なレイアウトには専用のテストは不要。作業の分け方は rule C1 に従う:既存のコードを変更する前に、そのファイルを変更したチケット（`scripts/history.py`）と、すべての利用箇所（`scripts/graph.py users`）を調べる。新しいコンポーネント、ディレクティブ、ヘルパーを書く前に、同じことをするものがリポジトリにないか（ほかの機能も含めて）探し、再利用したもの、または自作が必要な理由をレポートの **Shared code** 行に書く。
   - **小さな作業:** このサイクルをセッション内でそのまま行う。コミットは feature ブランチに行う。ベースブランチ上なら最初のコミットの前にブランチを作る。`<base>...HEAD` が空だと pre-pr-check がレビューするものがないため。
   - **大きな作業**（タスクが 3 つより多い、または複数のモジュールにまたがる）: part を順に使う: `writing-plans` → `using-git-worktrees` → `subagent-driven-development`。SDD 自身の finishing の手前で止める。ステップ 4 の `dk:pre-pr-check` は worktree 内の feature ブランチでマージ前に実行し、GO のときだけ `finishing-a-development-branch` が選択肢（マージ、PR、ブランチを残す）を示し、あなたが選ぶ。答える人がいなければブランチを残す。
4. **画面を実際に使う**（diff が画面を変える場合）: 画面を開き、受け入れ基準の操作を実際のポインターとキーボードで行い、スクリーンショットを確認し、問題はテストを先に書いて直す（`rules/ui-check.md`）。レポートには **UI check** の行があり、画面ファイルが diff にあるのに "no screen changed" と書くと `check_report.py` は通さない。開けない場合は理由を書き、ユーザーに確認を頼む。
5. **`dk:pre-pr-check` を実行する。**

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

**例（説明用）:** チケット「顧客がチェックアウトで割引コードを入力する」。
- grilling が尋ねる: 注文ごとにコードは 1 つか複数か、税の前に差し引くか後か、無効なコードのときに何を表示するか。
- spec は回答を Decisions に記録する。
- 小さな作業（モジュール 1 つ）なのでセッション内で行う: rule ごとにテスト、振る舞いごとにコミット。最後に pre-pr-check を実行する。

---

## 3.4 `dk:code-refactor`

**使う場面:** 技術的負債のチケット: **振る舞いを変えずに**モジュールを分割、統合、移動する。

**ステップ:**
1. **新しいインターフェースを固める。** 境界が不明確なら、`codebase-design` part を読む。
2. **まず characterization test を書く。** 公開インターフェースで、あらゆる入力について現在の振る舞いを固定する。バグに見える振る舞いも固定する: レポートに「suspect bug」として記録し、リファクタリング中は**修正しない**。
3. **rule C1 に従う:** 小さな作業では、セッション内で小さなステップで進め、各ステップの後にチェックし、各ステップをコミットする（feature ブランチに。ベースブランチ上なら先に作る）。大きな作業では、story-runner と同じように SDD の part を使う。
4. **`dk:pre-pr-check` を実行する。** レビューでは、「振る舞いの変更がないこと」と、固めたインターフェースを確認する。

**バグに見える振る舞いまで固定する理由:** lab では、リファクタリングのチケットを、300 件のランダムな入力でリファクタリング前後の振る舞いを比べて採点します。リファクタリング中に「ついでにバグを直す」と振る舞いが変わり、レビュアーはどこがリファクタリングでどこがバグ修正なのか判別できなくなります。

---

## 3.5 `dk:pre-pr-check`

**使う場面:** ブランチが完成し、これから PR を開くとき。他の 3 つの controller は最後に自分でこれを呼び出します。人が書いたブランチに対して直接呼び出すこともできます。

**Report-only モード:** リクエストに「コードを変更しない」とあれば、`.dev-kit/` の外のファイルは変更せず、ステップ 4 を省略する。レポートは書き、NO-GO なら古い PR body を削除する。

**ステップ:**
1. **チェックコマンドを今すぐ実行し**、出力を Evidence として残す。diff が空（base ブランチそのもの、またはマージ済み）なら停止する: review する対象がなく、verdict もない。review は HEAD を対象にする。未コミットの変更には手を触れず report に名前を記す。その場合 checks は HEAD ではなくそれらの変更の上で走るので、コミットするまで verdict は NO-GO になる。変更が残っている間は修正の前にあなたに確認する。baseline 外で失敗したテストは base ブランチで 1 回だけ実行する。そこでも失敗すれば既知として記録し report に名前を記す。そこで成功すれば新しい失敗とみなし、変更した部分と関係のないテストならあなたに尋ねる。判断はこの 1 回の実行（`.dev-kit/base-test-<sha>.log`）で決まり、不安定なテストを何度も再実行しない。ログで失敗しておらず、あなたも受け入れていないテストを「既知」とすると `check_report.py` が拒否する。新しい失敗、または実行できなかった check は、それだけで verdict を NO-GO にする。`git diff <base branch>...HEAD` を読み、基準引き下げの兆候を探す: 新しいテストがスキップされている、`noqa`/`ts-ignore` が追加されている、assert が削除されている、しきい値が下げられている。
2. **rule C2 に従ってレビューのレベルを選ぶ:**

   | レベル | 場面 | 内容 |
   |---|---|---|
   | Self-review | diff が 2 ファイル以下かつ 50 行未満（`git diff --shortstat` で測定） | `code-review` part を読み、その 2 つの軸を自分で適用する。subagent は起動しない |
   | 1 reviewer | それ以外すべて | `code-review` part を読む汎用の subagent を 1 つ |
   | 4 reviewers | あなたが求めたとき、または diff が auth/権限、シークレット、個人データ、マイグレーション、config/env に触れるとき | 並列で: `code-review` のレビュアー 2 人（それぞれ 1 軸）、`dk:security-auditor`、`dk:test-engineer` |

   各レビュアーは diff の範囲、spec/issue の文面、そしてコードグラフがあれば、変更された関数を使っている diff 外のファイルの一覧を受け取る（diff には現れないので、1 つずつ開いて確認する）。`file:line | blocker/major/minor | reason` を返す。この範囲を超える diff の self-review は、あなたが求めた場合を除き `check_report.py` が拒否する。
3. **結果を統合して** blocker/major/minor の尺度で 1 つの表にする。blocker が 1 つでも未解決、または check が失敗していれば `Verdict: NO-GO`、そうでなければ `GO`。受け入れ基準を満たさないことが確実な指摘は blocker とし、レポートには基準をすべて満たしているかを書く。
4. **blocker がある場合:** `receiving-code-review` part を読み、根拠を示して修正する（または理由を添えて反論する）。修正ごとにコミットし、ステップ 1 に戻る。blocker、major、失敗した check の修正は、もう 1 人のレビュアーが読む（範囲は最後にレビューしたコミットから HEAD まで）。最大 2 ラウンド。最後のレビューで見つかったものは、誰にも読まれない修正をせず、レポートに未解決のまま残す。そうした修正が `Last review` のコミットより新しい場合、`check_report.py` は GO を拒否する。
5. **finding の表を付けてレポートする。** GO で report-only モードでなければ、`pr` part に沿って `.dev-kit/reports/<name>.pr-body.md` を書く（Summary / Evidence / Merge Danger）。Evidence はステップ 1 の出力にする。

**例（説明用）:** 「部分返金」のブランチが権限と個人データに触れるため、4 reviewers で実行する。結果は NO-GO で、blocker は次のとおり:
- スタッフ以外のロールでも返金できてしまう。
- 返金を何度でも繰り返せる。
- 丸めが切り捨てではなく切り上げになっている。
- 顧客のメールアドレスが監査ログに漏れている。

file:line の表と、下書きの PR 本文が付く。

---

## 3.6 2 つのペルソナエージェント

| エージェント | 確認すること | ソース |
|---|---|---|
| `dk:security-auditor` | OWASP、シークレット、認証/認可、CVE のある依存関係 | agent-skills |
| `dk:test-engineer` | カバレッジ、エッジケース、エラーパス。テストが本当に正しい rule を確認しているか | agent-skills |

pre-pr-check が 4 reviewers のレベルを選んだときにだけ起動されます。ペルソナが別のペルソナを呼び出すことはありません。

---

## 3.7 `dk:brainstorm`

**使うとき:** アイデアはあるがまだ明確なカードがなく、コードを書く前に方針を比べて設計を決めたいとき。controller ではありません。コードもコミットも report も書きません。

**ステップ:**
1. **アイデアが触れる範囲を確認**（ファイル、ドキュメント、最近のコミット。コードグラフがあれば、先にリポジトリの地図を見る）。独立した複数のサブシステムにまたがるアイデアは分割し、1 つずつ扱います。
2. `grilling` part で**明確化**（新しい用語があれば `domain-modeling` も）。
3. トレードオフ付きで **2〜3 の方針を提案**し、推奨を先頭に置きます。選ぶのはあなたです。
4. **設計をセクションごとに提示**し、各セクションの確認を得てから次へ進みます。
5. `templates/spec.md` に沿って **spec を書く** `.dev-kit/specs/<feature>.md`、`Status: draft`。選んだ方針と却下した方針は Decisions に記録します。
6. spec を**セルフレビュー**（プレースホルダー、矛盾、スコープ、曖昧さ）し、そのあとあなたがファイルをレビューします。承認されると `Status: agreed` になり、`dk:story-runner` の実行を提案します。

`dk:story-runner` は `agreed` 済みの spec をそのまま使い、rule C1 に進みます。Superpowers の `brainstorming` を改変したものです（[UPSTREAM.md](../../UPSTREAM.md)）。

```mermaid
flowchart LR
    A["Context"] --> B["grilling"] --> C["2–3 approaches"] --> D["Design by section"] --> E["Spec (draft)"] --> F["Self-review + your review"] --> G["Status: agreed → dk:story-runner"]
```

---

## 3.8 `dk:ticket`

**使うとき:** Jira Cloud や Azure DevOps にあるチケットを controller のカードとしてリポジトリに取り込みたいとき、または「自分の未完了バグ」をまとめて取り込みたいとき。controller ではありません。ボードを読んで `.dev-kit/tickets/` に書くだけで、トリアージもコード変更もせず、既存のスキルは何も変わりません。

**ステップ:**
1. **ボード設定:** 完全なリンクならすぐ取り込みます。その後 `.dev-kit/config.yml` に `ticket:` セクションがなければ、リンクから作って書き、そのことを伝えます。ボード未接続のリポジトリでキーだけ、または条件を渡した場合は、`dk:init ticket` と同じ手順でまずあなたと一緒にボードを接続します。ボードを推測することはありません。
2. **認証情報:** `scripts/ticket.py check`。Jira は自分のターミナルで `ticket.py login jira` により保存した API トークン、Azure DevOps は `az login`(または PAT)を使います。 ボード外を指す画像はトークンなしで取得します。内部アドレス（localhost、LAN）はブロックしません。
3. リンクやキーで**取り込む**か、依頼内容から書いた JQL / WIQL で**検索**します。各チケットはボードの表示どおりに保たれます: 実際のフォーム順のセクション(組織ごとにフォームをカスタマイズするため Azure DevOps のレイアウトを読みます)、元の位置の画像、リンク(関連アイテム、PR、コミット)、添付、ボードの順のコメント。ストーリー配下の Task や Sub-task はストーリーのファイルに書かれ、ストーリー本文のあとに専用のセクションとストーリーの子アイテム一覧が付きます。 スプリントやチームを言葉で指定した場合は、まずボード上の正式な名前を調べます（`ticket.py names`）。条件に合うチケットが取り込んだ数より多いときは、そのことを伝えます。チケットは Feature または Epic ごとのフォルダーに入り（`1100-checkout/1200/`、なければ `no-feature/`）、index にはグループごとに表が 1 つあります。`ticket.group: sprint` ならスプリントごと、`none` ならグループ分けなしです。取り込み済みのチケットは元の場所に残るため、spec やレポート内のパスはそのまま使えます。グループのフォルダー全体を `dk:story-runner` のカードにもできます。
4. 必要なら**翻訳**(`ticket.<lang>.md`。原文が正本で、チケットが変わると翻訳は古いと表示されます)。
5. **次のスキル:** Bug → `dk:bug-fixer`、ストーリー → `dk:story-runner`(内容が薄いときは `dk:brainstorm`)、技術的負債 → `dk:code-refactor`、それ以外は質問します。`ticket.types` で上書きできます。チケットが 1 件なら、そのファイルをカードとしてすぐ実行するか尋ねます。

```mermaid
flowchart LR
    A["Link / key / filter"] --> B["check credentials"] --> C["ticket.py fetch | query"] --> D[".dev-kit/tickets/GROUP/KEY/ticket.md"] --> E["translate? (optional)"] --> F["next: dk:bug-fixer | story-runner | ..."]
```
