---
name: plan-writer
description: >-
  SPEC issueをもとに実装計画をGitHub issueとして発行するスキル。
  spec-writerで作成された仕様書issueを読み込み、PR単位のタスクに分解して、実装計画の親issueを1つと、各PRの作業内容をそのサブissueとして発行する。
  「計画書を作って」「実装計画issueを立てて」「実装計画を立てて」「PRに分割して」「SPECをPRに分けて」「タスク分解して」などの指示があったとき、またはspec-writer完了後・auto-implement実行前の計画作業全般で積極的に使用すること。
---

# 実装計画作成スキル

仕様書を読み込み、PR単位のタスクに分解した実装計画を**作業対象リポジトリのGitHub issue**として発行する。
各PRはレビュアーが1回のセッションで確認できるスコープに収める。

**issue構成:**

- **親issue 1件** — `[PLAN] {プロジェクト名}`。PR一覧・ブランチ戦略・全PR共通ルールを持つ
- **サブissue N件** — `[PR#01] {タイトル}`。各PRの作業内容・完了条件を持ち、親issueのサブissueとして紐付ける

PLAN.md等のMarkdownファイルとしてリポジトリに保存はしない。

> **重要:** 発行前にユーザーへドラフトやPR分割案の確認を求めない。まず親issueとサブissueを発行し、そのURLを提示したうえで修正点を確認する。修正は `gh issue edit` で同じissueに反映する。

## 作業フロー

### Step 1: 仕様書を読み込む

SPEC issueの番号・URLを受け取ったら本文を取得する:

```bash
gh issue view <SPEC issue番号> --repo <owner>/<repo> --json title,body -q .body
```

ユーザーが仕様書の本文、Markdownファイルのパス、またはPRを提示した場合はそれを読み込む。
仕様書が特定できない場合のみ、生成前にユーザーへ確認する。

### Step 2: issue発行先リポジトリを特定する

**実装作業を行うリポジトリに発行する。** SPEC issueがある場合は同じリポジトリを既定とする。

```bash
# 作業対象ディレクトリで実行する
gh repo view --json nameWithOwner -q .nameWithOwner
```

プロジェクトの `AGENTS.md` に発行先の定めがあれば、それに従う。
発行先を判定できない場合のみ、ユーザーに確認する。

### Step 3: ブランチ戦略を確認する

プロジェクトの `AGENTS.md` にブランチ運用の定めがあれば、それに従って起点ブランチとマージ先を決める。
定めがなければ、リポジトリのデフォルトブランチを起点ブランチとマージ先にする。

```bash
gh repo view --json defaultBranchRef -q .defaultBranchRef.name
```

親issueとサブissueの両方に起点ブランチとマージ先を明記する。

### Step 4: PR分割方針を決定する

仕様書の実装内容を分析し、以下の基準でPRを分割する。ここでユーザーに分割案の確認は求めない。

**分割基準:**
- スコープ: 実装ファイル1〜5本程度。レビュアーが1セッションで読み切れる量
- 各PRは独立してマージ可能にする（後続PRは前PRのマージを前提としてよい）
- 機能的に密結合なコードは同じPRに含める
- テストは実装と同じPRに含める
- インフラ・設定・CI変更は独立したPRにする

**PR番号の形式:** `PR#01`, `PR#02`, ... (2桁0埋め)

**記述原則:**
- ファイルパスは具体的に書く（抽象的な説明は避ける）
- 完了条件は検証可能な形で書く（「実装する」より「コマンドXでYが返る」）
- 仕様書に「実装順序」セクションがある場合は必ず参照して依存関係を反映する
- プロジェクトの `AGENTS.md` のコーディングルールを前提にした内容にする

### Step 5: 親issueを発行する

`references/template-parent-issue.md` のフォーマットで本文を作り、一時ファイル経由で発行する（一時ファイルはリポジトリ外に置き、発行後は削除してよい）。
この時点ではサブissueの番号が未確定なので、PR一覧表のissue列は空のままにしてよい（Step 7で更新する）。

```bash
gh issue create \
  --repo <owner>/<repo> \
  --title "[PLAN] {プロジェクト名}" \
  --body-file /tmp/plan-parent.md
```

本文には関連するSPEC issueを `関連仕様: #<SPEC issue番号>` の形で必ず記載する。

### Step 6: 各PRをサブissueとして発行し、親issueに紐付ける

PRごとに `references/template-sub-issue.md` のフォーマットで本文を作り、1件ずつ発行する。

```bash
gh issue create \
  --repo <owner>/<repo> \
  --title "[PR#01] {タイトル}" \
  --body-file /tmp/plan-pr01.md
```

発行したissueを親issueのサブissueとして紐付ける。サブissue紐付けAPIは**issue番号ではなく
issueのデータベースID**を要求するため、まずIDを取得する:

```bash
SUB_ID=$(gh api repos/<owner>/<repo>/issues/<サブissue番号> --jq .id)
gh api --method POST \
  repos/<owner>/<repo>/issues/<親issue番号>/sub_issues \
  -F sub_issue_id="$SUB_ID"
```

- `-F`（大文字）を使う。`-f`（小文字）は文字列として送るためAPIがエラーになる
- 全PR分をPR番号順に繰り返す

### Step 7: 親issueのPR一覧を更新する

サブissueの番号が確定したら、親issueのPR一覧表にissue番号を反映して本文を更新する:

```bash
gh issue edit <親issue番号> --repo <owner>/<repo> --body-file /tmp/plan-parent.md
```

### Step 8: ユーザーに確認する

発行した親issueとサブissueのURLを一覧でユーザーに提示し、修正点を確認する。

> 実装計画issueを発行しました。
> - 親issue: {親issue URL}
> - PR#01: {URL}
> - PR#02: {URL}
>
> 内容を確認して、修正したい点があれば教えてください。

修正指示を受けたら、**同じissueを更新する**（作り直さない）:

```bash
gh issue edit <issue番号> --repo <owner>/<repo> --body-file <本文ファイル>
```

PRの追加が必要になった場合は新しいサブissueを発行してStep 6の手順で親issueに紐付け、
PRが不要になった場合は該当サブissueをクローズして親issueのPR一覧から外す。

### Step 9: auto-implementへの連携を提案する

> 実装計画issueが完成しました。`auto-implement` スキルで実装を開始できます。どうしますか？

---

## 進捗の運用

- サブissueの「作業内容」チェックボックスは作業完了時にチェックを入れる
  （`gh issue edit <番号> --body-file` で本文を更新する）
- PR本文に `Closes #<サブissue番号>` を書き、マージ時にサブissueが自動クローズされるようにする
- 親issueのPR一覧表の「状態」列は、PRの進行に合わせて更新する
- 全サブissueがクローズされたら親issueをクローズする
- auto-implement スキルは、親issueとサブissueの進捗状態を更新する

## テンプレート参照

- `references/template-parent-issue.md` — 親issue（`[PLAN]`）用
- `references/template-sub-issue.md` — サブissue（`[PR#nn]`）用
