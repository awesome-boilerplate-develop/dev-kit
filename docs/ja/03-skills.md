<!-- i18n: source=docs/en/03-skills.md source_commit=v1.11.0 review=machine -->
[English](../en/03-skills.md) | [Tiếng Việt](../vi/03-skills.md) | [简体中文](../zh-CN/03-skills.md) | 日本語

> この翻訳は英語版より遅れる場合があります。正式な内容は英語版です: [03-skills.md](../en/03-skills.md)

# 3. Skills

4 つの controller は、それぞれ固有のステップの前に、共通の動作ブロックを持っています。

| ブロック | 意味 |
|---|---|
| **Parts** | ステップで言及されたときだけ part を読む。part は skill ではない |
| **Rules** | `rules/RULES.md` で on になっている rule を適用する: F1、F2、C1、C2、G1、T1、S1、O1、pre-pr-check では R1（[04](../en/04-rules.md)、英語） |
| **Graph** | リポジトリに codegraph/CRG のインデックスがあれば rule G1 に従って使い、なければ省略する |
| **Commands** | `.dev-kit/config.yml` があればそこからチェックコマンドとベースブランチを取る。なければ `make check` またはリポジトリのテストコマンドと `main` を使う |
| **Outputs** | すべて `.dev-kit/` に書く（rule O1）。`templates/report.md` に沿ったレポートで終える。重大度は blocker/major/minor の尺度を使う（rule S1） |

以下の例は**説明用で、実行はされていません**。実際の例は lab にあります。[06](../en/06-evidence.md)（英語）を参照してください。

---

## 3.1 `dk:init`

**使う場面:** マシンまたはリポジトリで初めて dev-kit を使うとき。セットアップを再確認するとき。または 1 つの部分だけやり直すとき: `dk:init index`（例えば新しい worktree で）、`dk:init baseline`、`dk:init standards [found|kit|own]`。

**原則:**
- **まず調査し、そのあと質問を 1 つずつ、決まった順番で行う。** 各質問には、エージェントが見つけたものと、文字付きの選択肢が示される: `A` は推奨の答えで「(Recommended)」と付けて内容を書き切り、`B`〜`D` は実際の代替案、最後の行は常に自分で答えを入力する「Other」（CLI に選択ツールがあればそれを使う。例: Antigravity の `ask_question`、Copilot の `ask_user`、omp の `ask`。Antigravity は自由入力用の「Write-in...」行を自分で追加する）。あなたの答えを待ってから次へ進む。「default」と「skip」は常に使える。コードがすでに答えているものは決して尋ねない。
- 再実行では、足りないものを確認して補うだけで、既存のファイルは上書きしない。
- 何かをインストールしたり、リポジトリの外を変更したりするときは、事前に確認する。
- `.dev-kit/` は個人用: 作成したものは一切コミットされず、`.gitignore` のような追跡されているファイルも編集しない。
- controller のロジックは含まない。

**ステップと質問（順番どおり）:**
1. **グラフツール:** `scripts/install-graph-tools.sh --check` で確認する。*質問は、足りないものがあるときだけ:* インストールするか。断られた場合は「G1 off」で続行する。`codegraph install` と `code-review-graph install` は決して実行しない（MCP、hook、指示ファイルを登録するため）。
2. **調査のみ、質問なし:** コマンド、ベースブランチ、スタック、linter がすでに強制しているもの、すでに `.dev-kit/` の下で追跡されているファイル、プロジェクト自身の `GLOSSARY.md`、`docs/adr/`、`CONSTRAINTS.md`。
3. *質問:* **コマンドとベースブランチ**（確認または修正）。ベースブランチは `origin/HEAD` だけでなく、最近の PR がマージされているブランチと照らし合わせる。両者が違う場合は、コミット日とコミット数の差を添えて選択肢として尋ねる。そのあと `*` を含む `.gitignore` を置いた `.dev-kit/` を作成し、`config.yml` を書く。
4. *質問:* **グラフのインデックス**（既定は yes。想定サイズはインデックス対象 1 ファイルあたり約 0.16 MB と 0.6 MB。約 850 ファイルで 136 MB と 529 MB を実測）。インデックスのフォルダが `git status` にまだ表示される場合（codegraph は自身の `.gitignore` を表示されたままにする）は、リポジトリの exclude ファイル（`git rev-parse --git-path info/exclude`。すべての worktree で共有）に追加する。`.dev-kit/` は決して追加しない。
5. **Baseline:** テストとビルドを一度実行し、出力を `.dev-kit/baseline-test.log` と `.dev-kit/baseline-build.log` に保存する（テストを二度実行しないため）。*質問は red のときだけ:* **停止**（先に直す）か、**既知の baseline として受け入れる**か。受け入れた場合は `.dev-kit/baseline.md` に書かれ、以後は、そのリストの**外**のテストが失敗したときだけ実行が失敗となる（rule B1）。テストが**実行できなかった**場合（パッケージの復元、認証、不足しているサービスなど）は、その旨を伝え、停止するか、`config.yml` で baseline を `not-measured` にしたまま続行するかを尋ねる。環境が整ったら `dk:init baseline` を再実行する。
6. **3 つの段階に分けた standards**（下記）。最初に *質問:* **クイック設定にするか詳細設定にするか**: クイック（Recommended）はエージェントが各 Recommended 行を自分で採用し、書き込む内容すべてを 1 回読み返して 1 回だけ尋ねる。読み返しはチェックリスト形式で、Recommended の項目にはチェックが入り（☑）、それ以外は空（☐）。`+ID`/`-ID`（ID が他のファイルと重なる場合は `file#ID`）で変えるか、kit ファイルごとの複数選択フォームで変える（チェックした項目は状態が切り替わる）。詳細はグループごとに尋ね、自分の規約のループと `CONSTRAINTS.md` の質問も含む。baseline が red のときはどちらでも尋ねる。仕様: [`skills/init/references/quick-setup.md`](../../skills/init/references/quick-setup.md)。実行記録（英語）: [1.6.0](../en/06-evidence.md#quick-setup-and-not-offered-items-on-omp-dev-kit-160)、[1.7.0](../en/06-evidence.md#pre-ticked-checklist-and-tick-forms-on-omp-dev-kit-170)。
7. *質問:* **`CONSTRAINTS.md`**（任意、既定は no）→ `.dev-kit/CONSTRAINTS.md`。プロジェクトに独自のものがある場合はスキップする。質問では、このファイルがあなたのリポジトリに何を加えるかを説明する（下記）。
8. **レポート** `.dev-kit/init-report.md`。そして `git status` が変わっていないことの確認。

**3 つの段階に分けた standards**（設計: [09](../en/09-init-and-standards.md)、英語、セクション 9.6）: スキャンがあなたのコードから見つけたもの、kit が提案するもの、そしてあなたが追加するもの。rule を書くのは、エージェントが知り得ないこと、または誤りやすいことが確認されたことだけで、命名やスタイルは対象外。
- **まず調査:** linter とコンパイラがカバーしている範囲、構造（レイヤー、データへのアクセス方法、モジュール、公開されているコントラクト、設定、権限キー。グラフで見つける）、社内ライブラリ（社内パッケージ、フレームワークのコントロールに対して何ファイルが使っているか、最近のファイルが何を使っているか、そのコンポーネント一覧）。そのあと `scripts/history_scan.py` で git の履歴を調べる: 一緒に変更されるファイル、フォルダにファイルが追加されるたびに変更されるファイル、リポジトリが繰り返し追加しているファイルの種類（それぞれの最新と最古のファイル）、1 年間変更のないフォルダ。コミットが 20 未満の履歴は短すぎると表示され、何も得られない。
- **ブレインストームのように、質問ごとに 1 グループ:** そのグループの一覧を詳しく示し（各項目について、何を求めるか、なぜか、このリポジトリのどこに当てはまるか。数は agent が実行したコマンドから得たもの。各項目がこのスタックに当てはまるかも示す。kit ファイルは、プラットフォームにかかわらず `applies_to` で提示されるため。kit ファイルには `validated` か `experimental` を付ける）、通常の返信として書き（推論の中だけにはしない）、選択肢では、残す項目も外す項目も、それが何かを数語で示してフォームだけで選べるようにし、そのあとに各部分に理由を 1 つ付けた **Recommended** の行を示す。「default」は Recommended を表示どおりに受け入れ、「skip」は何も採用せず、または項目ごとに答える。残したものはすべてこのリポジトリに属する。プロジェクトかチームかは尋ねない（現時点では 1 リポジトリずつ）。使用状況の根拠のない「X は Y を置き換える」という主張は、選択肢として尋ねられる。
- **段階 1、コードから見つけたもの:**
  1. **Architecture:** 調査が標準の一覧になる（原則 0 により kit に architecture のファイルはない）。近くのコードがすでに示していることは勧めない。
  2. 社内ライブラリごとに 1 グループ（古いバージョンをまだ許可するか、どのフレームワークのコントロールを引き続き許可するか）。
  3. **古いやり方と新しいやり方:** 同じことをする 2 つのやり方が並んでいる場合、全ファイルでの数と、この 1 年に追加されたファイルでの数を示す。新しいやり方を勧めるのは、最近のファイルが明らかにそれを使っているときだけで、そうでなければあなたが選ぶ。1 年間変更のないフォルダは尋ねるだけで、勧めることはない。
  4. **手本にするファイル:** リポジトリが繰り返し追加している種類のファイルについて、新しいファイルが従う最近のファイルを 1 つ示す。その種類の最新と最古のファイルの形が異なるときだけ提示する（最大 5 種類）。
  5. **一緒に行う変更**（「diff が X に触れるときは…」: 新しいファイルごとに 1 行増えるルート表、すべての言語ファイルに追加するキー、別のファイルと一致させるべきバージョン固定、手で編集してはいけない生成ファイル、ロールバックが必要なマイグレーション）。2 つ目の変更を書き手が行う必要があるときは rule、確認だけでよいときはレビュー専用のチェックになる。ツールがすでに報告する組み合わせや、rule の言い換えにはしない。
- **段階 2、kit からの提案:** リポジトリに合う Implement の項目を持つ kit ファイルごとに 1 グループ: `coding/review-basics`、`testing/basics`、`security/basics`、`ui/forms-and-actions`。
- **段階 3、あなた自身のもの（ループ）:** 調査から得たその他の提案と自由入力。コードを書くときの規約と、レビュアーが確認すべきこと・触れなくてよいことの両方が対象。そのあと、あなたが no と答えるまで、答えるたびに質問する。質問は文脈から組み立て、「ほかに何かありますか?」だけの質問にはしない: 直前に追加したもの、残した rule がカバーする範囲、まだどの rule も触れていない領域を最大 3 つ（根拠つき。例: 日付の扱いと、そのライブラリとファイル数）、そしてそれらの領域を名指しする質問 1 つ。
- **severity と Do not flag は別の質問にしない:** 各項目は severity つきで示される（kit の項目は自身のものを保つ。リポジトリの rule には agent が 1 つずつ提案し、あなたが変更できる）。Do-not-flag の一覧は、linter、コンパイラ、CI が強制していること、kit の行、リポジトリのノイズから agent が起草する。残した rule はコードを書くときに使われ（story-runner、bug-fixer、code-refactor）、レビューでは自身の severity で確認される（pre-pr-check）ので、同じことを二度尋ねない。`review/finding-quality` は常にオン。
- **読み返しは 1 回、そのあとファイルを書く:** すべてを段階ごとにまとめて読み返してあなたの確認を取り、各項目が対象とするトピックのファイルに書き込む。書き込み後、`scripts/check_standards.py` がファイルを確認する（frontmatter と `id` がパスと一致するか、`applies_to` の glob が追跡中のファイルに一致するか、セクション名、ID: トピックの文字と数字（`A` architecture、`C` coding、`U` ui、`O` ops…。レビュー専用のチェックは `V`）、重複なし、Review 行が挙げる ID がすべて定義済みか）。エージェントは OK が出るまで修正する。
- **あなたが自分の言葉で追加したものは、まず確認する:** agent は書き込む形のまま起草し（トリガー、適用範囲、新しいコードだけか既存コードも含むか、例外、深刻度）、コードと照らし合わせ（従っている箇所と従っていない箇所の数、衝突、ツールや残した rule がすでにカバーしているか、レビュアーが確認できるか）、「この意味で合っていますか?」と尋ねる: 草稿どおり、より狭く、より広く、またはあなたの修正。
- **提示しない項目:** コマンドでトリガーがないと分かった kit 項目（サーバーの handler がないときのサーバー側チェック、HTML、URL、WebView、shell、query の注入箇所がないときのインジェクションチェック、テストランナーがないときの testing 項目）は尋ねない。コマンドと件数を添えて 1 行で示し、Other で戻せる。トリガーの判断にコードを読む必要がある項目（secret、個人データ、エラー文）は常に尋ねる。
- 質問数の上限はない: ループはあなたが no と答えると終わる。headless の実行では各 Recommended の行をそのまま採用し、ループを終える。1 つの段階だけやり直すには `dk:init standards found`、`dk:init standards kit` または `dk:init standards own`。

**Kit の standards**（新しいバグで測定するまですべて `experimental`）: `review/finding-quality`（常にオン）、`coding/review-basics`、`security/basics`（OWASP Top 10:2025、ASVS 5.0）、`testing/basics`、`ui/forms-and-actions`（WCAG 2.2）。

**`CONSTRAINTS.md` と standards の違い。** どちらもセットアップの任意の部分ですが、答える問いが異なります:

| | Standards（`.dev-kit/standards/`） | `CONSTRAINTS.md` |
|---|---|---|
| 答える問い | このリポジトリではコードをどう書くか? | 変更はリリース前にどれだけ良くなければならないか? |
| 内容 | エージェントが推測できない rule。トピックごとで ID 付き（例: 「社内コントロールを使う」） | 各項目を検査するコマンド付きの数値（例: 「型エラーゼロ: `tsc --noEmit`」、「変更行のカバレッジ ≥ 80%」）、常に適用される下限（新しい `@ts-ignore`、stub、スキップされたテスト、secrets を入れない）、合意済みの例外 |
| 使われる場面 | 計画、コーディング、レビュー | `dk:pre-pr-check` のステップ 1: これを破る変更は blocker になる |
| 目的 | リポジトリに合うコード | エージェントが green にするために基準をこっそり下げられないようにする |

`CONSTRAINTS.md` がなくても、`dk:pre-pr-check` は差分内の新しいスキップ、抑制、削除された assert、緩められたしきい値を指摘します。このファイルが加えるのは、リポジトリがまだチェックしていない項目（カバレッジ、型エラー、セキュリティスキャン、パフォーマンスやアクセシビリティの予算）に対する数値のゲートです。質問が最大 4 つ増え（どの項目か、block か warn か、目標数値か「今日測定してそれを維持」か、許容できる最も遅いチェック）、ツールのインストールが必要になる場合もありますが、その場合は必ず先に尋ねます。この効果は dev-kit の lab では測定されていないため、既定は no です。この質問は `constraint-driven-development` の part（agent-skills）に由来します。

**出力:** `config.yml`、`.dev-kit/` ディレクトリ、あなたが選んだ standards、init のレポート。任意で `.dev-kit/CONSTRAINTS.md` とグラフのインデックス。コミットするものはありません。

---

## 3.2 `dk:bug-fixer`

**使う場面:** バグのチケット（パフォーマンスのバグ、つまり変更後に遅くなったものを含む）。

**ステップ:**
1. **再現し、根本原因を見つける。** 難しいバグやパフォーマンスのバグでは、`systematic-debugging` または `diagnosing-bugs` part を読んで従う。
2. **回帰テストを書く。** 正しい理由で失敗すること → 根本原因を修正する → テストが green になる。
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
3. **rule C1 に従う:**
   - **小さな作業:** セッション内でそのまま行う。テストを先に書き、振る舞いごとに 1 コミット。コミットは feature ブランチに行う。ベースブランチ上なら最初のコミットの前にブランチを作る。`<base>...HEAD` が空だと pre-pr-check がレビューするものがないため。
   - **大きな作業**（タスクが 3 つより多い、または複数のモジュールにまたがる）: part を順に使う: `writing-plans` → `using-git-worktrees` → `subagent-driven-development`。SDD 自身の finishing の手前で止める。ステップ 4 の `dk:pre-pr-check` は worktree 内の feature ブランチでマージ前に実行し、GO のときだけ `finishing-a-development-branch` が選択肢（マージ、PR、ブランチを残す）を示し、あなたが選ぶ。答える人がいなければブランチを残す。
4. **`dk:pre-pr-check` を実行する。**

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
1. **チェックコマンドを今すぐ実行し**、出力を Evidence として残す。diff が空（base ブランチそのもの、またはマージ済み）なら停止する: review する対象がなく、verdict もない。review は HEAD を対象にする。未コミットの変更には手を触れず report に名前を記す。その場合 checks は HEAD ではなくそれらの変更の上で走るので、コミットするまで verdict は NO-GO になる。変更が残っている間は修正の前にあなたに確認する。baseline 外で失敗した check、または実行できなかった check は、それだけで verdict を NO-GO にする。`git diff <base branch>...HEAD` を読み、基準引き下げの兆候を探す: 新しいテストがスキップされている、`noqa`/`ts-ignore` が追加されている、assert が削除されている、しきい値が下げられている。
2. **rule C2 に従ってレビューのレベルを選ぶ:**

   | レベル | 場面 | 内容 |
   |---|---|---|
   | Self-review | diff が 2 ファイル以下かつ 50 行未満（`git diff --shortstat` で測定） | `code-review` part を読み、その 2 つの軸を自分で適用する。subagent は起動しない |
   | 1 reviewer | それ以外すべて | `code-review` part を読む汎用の subagent を 1 つ |
   | 4 reviewers | あなたが求めたとき、または diff が auth/権限、シークレット、個人データ、マイグレーション、config/env に触れるとき | 並列で: `code-review` のレビュアー 2 人（それぞれ 1 軸）、`dk:security-auditor`、`dk:test-engineer` |

   各レビュアーは diff の範囲と spec/issue の文面を受け取り、`file:line | blocker/major/minor | reason` を返す。
3. **結果を統合して** blocker/major/minor の尺度で 1 つの表にする。blocker が 1 つでも未解決、または check が失敗していれば `Verdict: NO-GO`、そうでなければ `GO`。
4. **blocker がある場合:** `receiving-code-review` part を読み、根拠を示して修正する（または理由を添えて反論する）。修正ごとにコミットし、ステップ 1 に戻る。最大 2 ラウンド。
5. **finding の表を付けてレポートする。** GO で report-only モードでなければ、`pr` part に沿って `.dev-kit/reports/pr-body.md` を書く（Summary / Evidence / Merge Danger）。Evidence はステップ 1 の出力にする。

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
1. **アイデアが触れる範囲を確認**（ファイル、ドキュメント、最近のコミット）。独立した複数のサブシステムにまたがるアイデアは分割し、1 つずつ扱います。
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
1. **ボード設定:** 完全なリンクならすぐ取り込みます。その後 `.dev-kit/config.yml` に `ticket:` セクションがなければ、リンクから作って書き、そのことを伝えます。
2. **認証情報:** `scripts/ticket.py check`。Jira は自分のターミナルで `ticket.py login jira` により保存した API トークン、Azure DevOps は `az login`(または PAT)を使います。 ボード外を指す画像はトークンなしで取得します。内部アドレス（localhost、LAN）はブロックしません。
3. リンクやキーで**取り込む**か、依頼内容から書いた JQL / WIQL で**検索**します。各チケットはボードの表示どおりに保たれます: 実際のフォーム順のセクション(組織ごとにフォームをカスタマイズするため Azure DevOps のレイアウトを読みます)、元の位置の画像、リンク(関連アイテム、PR、コミット)、添付、ボードの順のコメント。ストーリー配下の Task や Sub-task はストーリーのファイルに書かれ、ストーリー本文のあとに専用のセクションとストーリーの子アイテム一覧が付きます。
4. 必要なら**翻訳**(`ticket.<lang>.md`。原文が正本で、チケットが変わると翻訳は古いと表示されます)。
5. **次のスキル:** Bug → `dk:bug-fixer`、ストーリー → `dk:story-runner`(内容が薄いときは `dk:brainstorm`)、技術的負債 → `dk:code-refactor`、それ以外は質問します。`ticket.types` で上書きできます。チケットが 1 件なら、そのファイルをカードとしてすぐ実行するか尋ねます。

```mermaid
flowchart LR
    A["Link / key / filter"] --> B["check credentials"] --> C["ticket.py fetch | query"] --> D[".dev-kit/tickets/KEY/ticket.md"] --> E["translate? (optional)"] --> F["next: dk:bug-fixer | story-runner | ..."]
```
