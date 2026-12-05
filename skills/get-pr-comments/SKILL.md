---
name: get-pr-comments
description: >-
  GitHubCLIを使ってPRのレビュー関連コメントを自動取得するスキル。
  インラインコードコメント、レビューサマリ、PR会話コメントをまとめて取得し、CopilotレビューとCodexレビューの両方に対応する。
  「PRコメントを取得して」「レビューコメントを見て」「PRのフィードバックを確認して」
  「PRに対するレビューを取得して」「コードレビューのコメントを確認したい」「PRの指摘を見て」
  などの指示があったときに使用する。
  コードレビューの結果を確認したり、PRのフィードバックに基づいて修正を行う前にも積極的に使用すること。
---

# PRコメント取得スキル

GitHub CLI を使ってPRのレビュー関連コメントを取得し、標準出力のMarkdownを会話内でユーザーに提示する。

GitHub上のPRレビュー関連コメントは投稿先APIが分かれるため、以下の3種類をすべて取得する:

| 種別 | API | 主な用途 |
|---|---|---|
| インラインレビューコメント | `pulls/<PR番号>/comments` | diff上のコードコメント |
| レビューサマリ | `pulls/<PR番号>/reviews` | review state、review本文 |
| PR会話コメント | `issues/<PR番号>/comments` | PR Conversation上のコメント。Codexの指摘なしコメントがここに出ることがある |

## 前提条件

- GitHub CLI (`gh`) がインストール済みで認証済みであること (`gh auth status` で確認)
- Python 3 がインストール済みであること（Linux / macOS のみ）
- **PRコメントを取得したいリポジトリのルートディレクトリに移動してから実行すること**（スクリプトはカレントディレクトリの `git remote` をもとにリポジトリを特定するため、異なるリポジトリのディレクトリにいると正しく動作しない）

## 実行手順

### 1. OSを確認してスクリプトを選択する

- **Windows**: `get_pr_comments.ps1` を使用する
- **Linux / macOS**: `get_pr_comments.sh` を使用する

スクリプトはこのスキルのディレクトリの `scripts/` にある。

### 2. スクリプトを実行する

**Windows（PowerShell）**

```powershell
# 現在のブランチのPRコメントを取得（PR番号を自動検出）
& "{スキルのディレクトリ}\scripts\get_pr_comments.ps1"

# PR番号を明示的に指定する場合
& "{スキルのディレクトリ}\scripts\get_pr_comments.ps1" -PrNumber 123
```

**Linux / macOS（bash）**

```bash
# 現在のブランチのPRコメントを取得（PR番号を自動検出）
bash {スキルのディレクトリ}/scripts/get_pr_comments.sh

# PR番号を明示的に指定する場合
bash {スキルのディレクトリ}/scripts/get_pr_comments.sh 123
```

> `{スキルのディレクトリ}` は get-pr-comments スキルのディレクトリの絶対パスに置き換えること。

### 3. 出力を解釈してユーザーに提示する

スクリプトは GitHub API から取得した JSON を Markdown に変換して標準出力に表示する。
リポジトリ内のファイルは作成・更新しない。

**主なフィールド:**

| フィールド | 説明 |
|---|---|
| `path` | コメントが付いているファイルのパス |
| `line` | コメントが付いている行番号 |
| `original_line` | 変更前の行番号（`line` が null の場合に参照） |
| `diff_hunk` | コメントが付いているコードの差分 |
| `body` | コメントの本文 |
| `user.login` | コメントを投稿したユーザー名 |
| `created_at` | コメントの投稿日時 |
| `state` | レビューサマリの状態（`COMMENTED`、`CHANGES_REQUESTED` など） |
| `commit_id` | レビュー対象コミット |

**提示フォーマット:**

1. インラインレビューコメント、レビューサマリ、PR会話コメントの件数を最初に示す
2. 種別ごとにセクションを分けて表示する
3. インラインコメントは「投稿者」「対象行」「diff」「コメント内容」を明示する
4. レビューサマリは「投稿者」「state」「対象commit」「本文」を明示する
5. PR会話コメントは「投稿者」「投稿日時」「本文」を明示する
6. コメントが0件の種別は、その種別にコメントがないことを明記する

## Codexレビューの判定

Codexレビューでは、指摘なしの場合にPR会話コメントへ `Codex Review: Didn't find any major issues.` のようなコメントが投稿されることがある。
そのため、Codexレビュー確認時もこのスキルを使い、標準出力の「PR会話コメント」と「レビューサマリ」と「インラインレビューコメント」をすべて確認する。

## エラー対処

| エラーメッセージ | 対処法 |
|---|---|
| `git remote 'origin' が見つかりません` | リポジトリのルートディレクトリで実行しているか確認する |
| `GitHub リポジトリの URL を解析できませんでした` | `git remote get-url origin` で URL を確認し、GitHub のリポジトリであるか確認する |
| `PR番号を自動検出できませんでした` | 現在のブランチにPRが存在しない可能性がある。`-PrNumber` (Windows) または引数 (Linux) でPR番号を明示的に指定する |
| `gh: command not found` | GitHub CLI をインストールし `gh auth login` で認証する |
