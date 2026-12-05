# セルフレビューフェーズ（ステップ7〜9）

auto-implement のセルフレビュー手順。
セルフレビュー方式が `codex` または `worker` のときに読む（`none` の場合は読まない）。
使用モデル・静的解析（ステップ4）・テスト（ステップ5）は `SKILL.md` を参照する。

## 7. セルフレビューを実施する

PRを発行したあと、ローカルでセルフレビューを行う。
ここではレビューの実施のみを行い、指摘の投稿と修正はステップ8〜9で行う。

指摘ごとに次を記録する（ステップ8の投稿に使う）:

- 重要度（🔴Critical / 🟡Warning / 🟢Suggestion）
- 場所（ファイルパスと行番号）
- 指摘内容と修正案

### `codex`

Codexにレビューを依頼する。
モデルは `SKILL.md` の「使用モデル」に従って `CODEX_MODEL` に取得し、レビュー観点・出力フォーマットは `code-review` スキルに従わせる。

**`code-review` スキルの本文と差分を stdin に同梱して渡す。** この実行環境では Codex のサンドボックス（bubblewrap）が名前空間を作成できず、Codex が自分でファイルを読もうとするとすべて失敗する（`bwrap: No permissions to create a new namespace`）。
「`.agents/skills/code-review/SKILL.md` を参照して」とだけ指示すると、スキルを読めないまま diff だけの静的レビューになるため、必要な情報はこちらから渡す。

```bash
BASE=<PRのbaseブランチ>   # スタックPRなら前のPRブランチ
SKILLS_DIR=<auto-implementスキルのディレクトリ>/..
{
  echo "## レビュー観点（code-review スキル）"
  cat "$SKILLS_DIR/code-review/SKILL.md"
  echo
  echo "## プロジェクトの規約（AGENTS.md）"
  cat AGENTS.md
  echo
  echo "## レビュー対象の差分"
  git diff $BASE...HEAD
} | codex exec -m "$CODEX_MODEL" "stdinには code-review スキル（レビュー観点・出力フォーマット）、プロジェクトの AGENTS.md、レビュー対象のgit diffをこの順に含めています。スキルに従ってコードレビューを行い、指摘ごとに重要度（🔴Critical / 🟡Warning / 🟢Suggestion）・ファイルと行・内容・修正案を標準出力に返してください。ファイルの読み取りコマンドは実行環境の制約で失敗するため、実行せずに渡された内容だけでレビューしてください。"
```

リポジトリルートで実行する。`AGENTS.md` がないプロジェクトでは、その見出しと `cat AGENTS.md` を除く。
`AGENTS.md` が変更対象のパスごとに参照スキルを定めている場合は、該当するスキルの `SKILL.md` も同じ stdin に追加して渡す。
周辺コードの確認が必要な差分（呼び出し元の契約や既存の分岐に依存する変更など）では、関係するファイルも `cat` で同じ stdin に追加して渡す。

Codex の出力に「サンドボックス」「bwrap」「読み取れなかった」といった記述があれば、スキルや対象ファイルが渡せていない。
stdin の内容を見直して再実行し、それでも解消しなければユーザーに報告する。

標準出力の指摘内容を精査し、妥当な指摘を選別してステップ8へ進む。

**Codexセルフレビューは1PRにつき最大3回まで。** 3回目以降は残った指摘を自分で判断して打ち切り、次のフェーズへ進む。
レートリミットに達した場合はスキップせず、復活を待って再試行する。
Codexが動作しない場合はユーザーに報告し、`worker` への切り替えかスキップかを確認する。

### `worker`

作業者自身が `code-review` スキルに従い、差分を静的にレビューする。結果はステップ8で投稿する。

## 8. 指摘をPRコメントとして投稿する

`code-review` スキルの「PRコメントとして投稿する場合」に従い、**指摘1件につき1コメント**を投稿する。
1コメントにまとめると、指摘ごとの対応状況を追えなくなるため。

```bash
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
PR_NUMBER=$(gh pr view --json number -q .number)
COMMIT_ID=$(gh pr view $PR_NUMBER --json headRefOid -q .headRefOid)

# インラインコメント（ファイル・行を特定できる指摘）
gh api repos/$REPO/pulls/$PR_NUMBER/comments \
  --method POST \
  -f body="<コメント本文>" \
  -f commit_id="$COMMIT_ID" \
  -f path="<ファイルパス>" \
  -F line=<行番号> \
  -f side=RIGHT

# PR会話コメント（ファイルを特定できない設計上の指摘）
gh pr comment $PR_NUMBER --body "<コメント本文>"
```

投稿したコメントIDは、ステップ9の返信に使うため記録する。

指摘が0件の場合も、その旨をPR会話コメントとして投稿する。
実施して指摘がなかったのか、実施していないのかを後から区別できるようにするため。

```bash
gh pr comment $PR_NUMBER --body "セルフレビュー（<実施方式>）を実施し、指摘はありませんでした。"
```

0件の場合はステップ9を省略して次のフェーズへ進む。

## 9. 指摘を修正して返信する

投稿した指摘へ1件ずつ対応する。

1. 指摘を修正する
2. **指摘1件につき1コミット**でコミットし、`git rev-parse HEAD` でコミットIDを取得する
3. 静的解析（ステップ4）とテスト（ステップ5）を実行する
4. pushする
5. 該当コメントへ対応内容を返信する

```bash
gh api repos/$REPO/pulls/$PR_NUMBER/comments/<COMMENT_ID>/replies \
  --method POST \
  -f body="<コミットID> で対応しました。<修正理由の説明>"
```

修正しないと判断した指摘にも理由を返信する。判断の記録がないと、後続のレビューで同じ指摘が繰り返されるため。
