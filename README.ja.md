<!-- i18n: source=README.md source_commit=v1.28.0 review=machine -->
[English](README.md) | [Tiếng Việt](README.vi.md) | [简体中文](README.zh-CN.md) | 日本語

> この翻訳は英語版より遅れる場合があります。正式な内容は英語版です: [README.md](README.md)

# dev-kit

[![Release](https://img.shields.io/github/v/release/awesome-boilerplate-develop/dev-kit)](https://github.com/awesome-boilerplate-develop/dev-kit/releases) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) [![docs](https://github.com/awesome-boilerplate-develop/dev-kit/actions/workflows/docs.yml/badge.svg)](https://github.com/awesome-boilerplate-develop/dev-kit/actions/workflows/docs.yml)

かんばんカードの作業（ストーリー、バグ、リファクタリング、PR を開く前のチェック）のための agent skill セットです。skill が従う各 rule には根拠を添えて一覧にしており、lab で効果がなかった rule は off にしています。

**Claude Code**（リファレンス）、**Codex**、**GitHub Copilot CLI**、**Antigravity**、**OpenCode**、**omp** で動作します。

## Skills

| Skill | 使う場面 |
|---|---|
| `dk:init` | リポジトリでの初回: ツールを確認し、`.dev-kit/config.yml` を書き、テストの baseline を記録する |
| `dk:brainstorm` | まだ明確なカードのないアイデア: 方針を比べ、`dk:story-runner` 用の spec を決める。コードは書かない |
| `dk:ticket` | Jira Cloud / Azure DevOps のチケット: 画像・リンク・添付・コメントごと `.dev-kit/tickets/` に取り込み、上のスキルの入力にして、次に使うスキルを示す。読み取り専用で分析はしない |
| `dk:story-runner` | 機能/ストーリーのカード: 確認、spec、テスト付きの実装、そのあと `dk:pre-pr-check` |
| `dk:bug-fixer` | バグのカード（パフォーマンスの回帰を含む）: 根本原因、回帰テスト、修正 |
| `dk:code-refactor` | 技術的負債のカード: 振る舞いを変えずに再構成する |
| `dk:pre-pr-check` | 完成したブランチ: チェックを実行し、リスクに応じた深さでレビューし、レポートと PR の文面を書く |

plugin 名は `dk` です。CLI によっては skill が `dk:` 接頭辞なしで表示されます。

## インストール

各 CLI にインストールと更新のコマンドがあります。更新後は新しいセッションを開いてエージェントに新しい skill を読み込ませます。バージョンは CLI のプラグイン一覧で確認できます（変更点は `CHANGELOG.md`）。

### Claude Code

インストール：

```bash
claude plugin marketplace add awesome-boilerplate-develop/dev-kit
claude plugin install dk@dev-kit
```

更新し、Claude Code を再起動：

```bash
claude plugin marketplace update dev-kit
claude plugin update dk@dev-kit
```

セッション内では `/plugin marketplace add awesome-boilerplate-develop/dev-kit` と `/plugin install dk@dev-kit`。更新は `/plugin marketplace update dev-kit` のあと `/plugin` で `dk` を更新します。

### Codex

インストール：

```bash
codex plugin marketplace add awesome-boilerplate-develop/dev-kit
codex plugin add dk@dev-kit
```

更新：

```bash
codex plugin marketplace upgrade dev-kit
codex plugin add dk@dev-kit
```

### GitHub Copilot CLI

インストール：

```bash
copilot plugin marketplace add awesome-boilerplate-develop/dev-kit
copilot plugin install dk@dev-kit
```

更新：

```bash
copilot plugin marketplace update dev-kit
copilot plugin update dk@dev-kit
```

### Antigravity

インストール：

```bash
agy plugin install https://github.com/awesome-boilerplate-develop/dev-kit
```

更新するには同じコマンドをもう一度実行します（既存のコピーを置き換えます）。

### omp

インストール：

```bash
omp plugin marketplace add awesome-boilerplate-develop/dev-kit
omp plugin install dk@dev-kit
```

更新：

```bash
omp plugin marketplace update dev-kit
omp plugin upgrade dk@dev-kit
```

### OpenCode

OpenCode は skill をフォルダから読み込むため、リポジトリを clone して skill をユーザーの skill フォルダにリンクします:

```bash
git clone https://github.com/awesome-boilerplate-develop/dev-kit ~/dev-kit
mkdir -p ~/.config/opencode/skills
for s in ~/dev-kit/skills/*; do ln -s "$s" ~/.config/opencode/skills/; done
```

そのあと、`~/.config/opencode/opencode.json` で OpenCode に kit フォルダの読み取りを許可します:

```json
{ "permission": { "external_directory": { "~/dev-kit/**": "allow" } } }
```

更新するには、クローンを pull し、skill フォルダーが増えた場合に備えてリンクし直します：

```bash
git -C ~/dev-kit pull
for s in ~/dev-kit/skills/*; do ln -sfn "$s" ~/.config/opencode/skills/; done
```

更新コマンドは Codex、Antigravity、omp では 2026-10-15 の各リリースで、Claude Code では 2026-10-25（1.7.5 から 1.9.1）に実際に実行しました。Copilot の行は `copilot plugin --help` に基づいており、ここでは実行していません。

### その他の CLI

- **非対応:** Gemini CLI（Google は無料枠のユーザーを Antigravity に移行しました）、pi（pi のコアに subagent ツールがありません）、Cursor（一度も検証できなかったため削除しました）。

CLI ごとの詳細（インストール先、subagent ツール、既知の注意点）: [`harness/`](harness/README.md)。

## クイックスタート

1. エージェントでリポジトリを開き、**`dk:init` を使う**よう頼みます。まずリポジトリを調べ、そのあと少数の質問を 1 つずつ行い（コマンド、グラフのインデックス、あなた自身のルール、トピックごとの standards チェックリストとコードから提案される rule）、`.dev-kit/` を作成して、現在のテストの baseline を記録します。
2. カードを名前で渡します:

   ```text
   Use dk:bug-fixer for this card: "Checkout total drops to 0 when two promotions apply."
   ```

3. 終わると、コミット、`.dev-kit/reports/` の短いレポート、そして `dk:pre-pr-check` による GO / NO-GO の verdict が得られます。

## 仕組み

- **薄い controller。** 各 controller は、セッション内で直接作業する短い skill です。controller が借りる長めの playbook（TDD、デバッグ、計画、レビューなど）は `parts/` にあり、ステップで必要になったときだけ読み込まれるため、セッション開始時にコンテキストを消費しません。
- **根拠のある rule。** [`rules/RULES.md`](rules/RULES.md) に各 rule、その on/off の状態、根拠を載せています。ワークフローの rule（F1、F2、C1、C2）は lab で測定しました。レビューと出力の rule（B1、R1、S1、T1、O1）は公開されているレビューの実践と監査に基づいています。G1 は測定結果が中立でしたが、コストが低いため残しています。実験的な rule は、その rule の元になっていないタスク 5 件以上で効果があった場合にだけ on にします。
- **リスクに応じたレビューの深さ。** `dk:pre-pr-check` は、diff の大きさと種類から、self-review、レビュアー 1 人、または 4 人（standards、spec、セキュリティ、テスト）のいずれかを選びます。
- **機械でチェックするレポート。** [`scripts/check_report.py`](scripts/check_report.py) は、すべての finding（certain でも suspect でも）が変更されたコード内の `file:line` を示し、certain の finding が一般的な「テスト不足」の指摘ではなく、存在する rule だけを引用し、レポートがレビューしたコミット範囲を記すまで、レポートを受け付けません。[`scripts/check_standards.py`](scripts/check_standards.py) は `dk:init` が書く standards ファイルを確認します。
- **個人用で、push されない。** dev-kit が書くもの（config、specs、plans、reports、あなたのプロジェクトの standards）はすべて `.dev-kit/` に置かれ、このフォルダは git から自分自身を無視します。dev-kit は `.gitignore`、`CLAUDE.md`、`AGENTS.md` など、追跡されているファイルを一切編集しません。
- **階層化された standards。** kit の standards、共有フォルダ（`standards.team`。現時点では手動で設定し、`dk:init` はリポジトリにだけ書き込みます）、`.dev-kit/standards/` にあなた自身のプロジェクトの standards。各レビュアーは自分の役割に合うトピックだけを受け取ります。
- **コードグラフ（任意）。** [Graphify](https://github.com/Graphify-Labs/graphify) のグラフ（手元のマシンで、LLM を使わずに構築）があれば、controller はコードを探し、blast radius を測り、変更された関数のうちどのテストにも名前が出てこないものをレビュー前に一覧にします。

## 測定したこと

- **Lab**（265 回の実行、主に Haiku 5.5、サンプルアプリと SWE-bench Verified の Django タスク 13 件）: コード品質はモデルに単独で作業させた場合と同等で、コストは約 2 倍です。追加のコストはレビュー層と artifact に使われ、コードがより正しくなるわけではありません。
- **実際のバグに対する backtest**（非公開の Angular リポジトリ、Sonnet 5.5）: レビューのステップを強制すると、`detect-changes` の利用が 2/6 から 6/6 の PR に増えました。実際のバグを捕捉できるかは、実行ごとに大きくばらつきます。
- **社内 UI コントロールのプロジェクト rule** がエージェントの書くコードを変えました（rule があると社内タグ 6 件と 10 件、rule がないと Material タグ 18 件と 16 件）: エージェントが自力では知り得ない知識なので、最も明確な成果です。

詳細と限界: [docs/en/06-evidence.md](docs/en/06-evidence.md)。

## ドキュメント

- [ドキュメント索引](docs/ja/README.md): 概要、アーキテクチャ、各 skill、rule、セットアップと日常の使い方、根拠、メンテナンス。
- [セットアップと使い方](docs/ja/05-setup-and-usage.md) · [Skills](docs/ja/03-skills.md) · [用語集](docs/ja/glossary.md)
- 翻訳: ベトナム語、簡体字中国語、日本語（先頭の言語リンクを参照）。英語版が正式です。

## コントリビュート

[CONTRIBUTING.md](CONTRIBUTING.md) を参照してください: 実行するチェック、バージョニング、ドキュメントの翻訳方法。変更は [CHANGELOG.md](CHANGELOG.md) に記載しています。

## ライセンス

MIT。[LICENSE](LICENSE) を参照してください。[Superpowers](https://github.com/obra/superpowers)、[mattpocock/skills](https://github.com/mattpocock/skills)、[agent-skills](https://github.com/addyosmani/agent-skills) からコピーした部分は、それぞれの MIT ライセンスを [`LICENSES/`](LICENSES/) に保持しています。[UPSTREAM.md](UPSTREAM.md) も参照してください。
