# Copilotレビュー（依頼〜完了確認）

GitHub Copilot Code Review の依頼・成否確認・完了待機の手順。
PR発行時レビュー方式が `copilot` のときに読む。

## 前提条件

GitHub Copilot Code Review が Organization またはリポジトリで有効になっていること。
Copilotがレビュアーリストに表示されない場合、Organization管理者が以下を確認する:

`Organization Settings → Copilot → Code review → Enable`

## 依頼する

Copilotをレビュアーとして追加する。

```bash
gh pr edit <PR番号> --add-reviewer @copilot
```

**`@copilot` と書くこと。** `Copilot`（`@`なし）だと `Could not resolve user` エラーになる。

`--add-reviewer @copilot` はエラーなく終了しても実際には追加されていない場合があるため、必ずAPI経由で確認する。

```bash
gh api repos/<owner>/<repo>/pulls/<PR番号> --jq '.requested_reviewers[].login'
```

- **`Copilot` が含まれる** → 依頼成功
- **出力が空または `Copilot` が含まれない** → Copilot Code Review が無効、またはトークン失効。依頼失敗として呼び出し元へ伝える

## 完了を待機する（レビュー結果を待つ場合）

現時点のレビュー件数を確認する。

```bash
gh api repos/<owner>/<repo>/pulls/<PR番号>/reviews \
  --jq '[.[] | select(.user.login | startswith("copilot"))] | length'
```

Copilot のbotアカウント名は `copilot-pull-request-reviewer[bot]` であり、`"Copilot"` の完全一致では永遠に0が返る。
必ず `startswith("copilot")` でフィルタする。

- **件数が1以上** → レビュー完了。コメントの確認へ進む
- **件数が0** → `ScheduleWakeup` で3分後に再確認する

```
ScheduleWakeup(
  delaySeconds=180,
  reason="Copilotレビュー待機 PR#<PR番号>",
  prompt="PR#<PR番号>（リポジトリ: <owner>/<repo>）のCopilotレビューが完了しているか確認する。
完了していれば get-pr-comments スキルでレビューコメントを取得してレビュー対応を続ける。
まだ完了していなければ再度 ScheduleWakeup で3分後に確認する。"
)
```

レビュー完了はハーネスが追跡できない外部イベントのため、bashの待機ループではなく `ScheduleWakeup` でポーリングする。
