# Codexレビュー（依頼〜完了確認）

Codex code review の依頼・完了待機の手順。
PR発行時レビュー方式が `codex` のときに読む。

## 前提条件

対象リポジトリでCodex code reviewが有効になっていること。
Codexが反応しない場合は以下を確認する:

- Codex code review settingsで対象リポジトリのCode reviewが有効か
- GitHub AppのRepository accessに対象リポジトリが含まれているか

## 依頼する

PRコメントで依頼する。

```bash
gh pr comment <PR番号> --body "@codex review this pull request"
```

> **Codexレビューは1PRにつき1回のみ依頼する。**
> 指摘に対応してpushした後、`@codex review this pull request` を再投稿してはならない。
> 再レビュー→新たな指摘→再修正→再レビュー…の無限ループに陥り、PRがマージできなくなるため。
> 唯一の例外は、後述の `eyes` リアクションが付いておらず依頼自体が認知されていない場合の再投稿。

## 完了を待機する（レビュー結果を待つ場合）

`get-pr-comments` スキルでレビュー関連コメントを取得する。
Codexはインラインコメント・レビューサマリ・PR会話コメントのいずれにも投稿する可能性があるため、出力の3セクションすべてを確認する。

- **`Codex Review: Didn't find any major issues.` がある** → 指摘なしとしてレビュー完了
- **Codexのinlineコメントまたはreviewコメントがある** → レビュー完了。コメントの確認へ進む
- **まだコメントがない** → レビュー依頼コメントへのリアクションを確認する

```bash
gh api repos/<owner>/<repo>/issues/comments/<COMMENT_ID>/reactions \
  --jq '[.[] | select(.user.login == "chatgpt-codex-connector[bot]" and .content == "eyes")] | length'
```

`chatgpt-codex-connector[bot]` の `eyes` リアクションが付いていれば、レビュー依頼は認知されている。

- **`eyes` あり** → レビュー実行中とみなし `ScheduleWakeup` で3分後に再確認する
- **`eyes` なし** → 依頼が認知されていないため `gh pr comment <PR番号> --body "@codex review this pull request"` で再投稿し、`ScheduleWakeup` で3分後に再確認する

```
ScheduleWakeup(
  delaySeconds=180,
  reason="Codexレビュー待機 PR#<PR番号>",
  prompt="PR#<PR番号>（リポジトリ: <owner>/<repo>）のCodexレビューが完了しているか確認する。
完了していればレビューコメントを取得してレビュー対応を続ける。
まだ完了していなければ、レビュー依頼コメントに chatgpt-codex-connector[bot] の eyes リアクションが
付いているか確認する。付いていなければ @codex review this pull request を再投稿し、
再度 ScheduleWakeup で3分後に確認する。付いていれば再投稿せずに3分後再確認する。"
)
```
