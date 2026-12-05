#!/bin/bash
set -euo pipefail

PR_NUMBER="${1:-}"

# リポジトリ情報を git remote から取得
REMOTE_URL=$(git remote get-url origin 2>/dev/null) || {
    echo "Error: git remote 'origin' が見つかりません" >&2
    exit 1
}

# URL から owner/repo を解析（HTTPS・SSH 両対応）
# bash の ERE は non-greedy 非対応のため [^/]+ で区切り、%.git で拡張子を除去する
if [[ "$REMOTE_URL" =~ github\.com[:/]([^/]+)/([^/]+) ]]; then
    OWNER="${BASH_REMATCH[1]}"
    REPO="${BASH_REMATCH[2]%.git}"
else
    echo "Error: GitHub リポジトリの URL を解析できませんでした: $REMOTE_URL" >&2
    exit 1
fi

# PR番号が未指定の場合は現在のブランチから自動検出
if [ -z "$PR_NUMBER" ]; then
    PR_NUMBER=$(gh pr view --json number --jq .number 2>/dev/null) || {
        echo "Error: PR番号を自動検出できませんでした。引数で指定してください: $0 <PR番号>" >&2
        exit 1
    }
fi

# GitHub上のPRレビュー関連コメントは3系統に分かれる。
TMP_INLINE=$(mktemp)
TMP_REVIEWS=$(mktemp)
TMP_ISSUE=$(mktemp)
trap 'rm -f "$TMP_INLINE" "$TMP_REVIEWS" "$TMP_ISSUE"' EXIT

gh api --paginate "repos/$OWNER/$REPO/pulls/$PR_NUMBER/comments" --jq '.[]' > "$TMP_INLINE" || {
    echo "Error: PRインラインレビューコメントの取得に失敗しました (PR番号: $PR_NUMBER)" >&2
    exit 1
}
gh api --paginate "repos/$OWNER/$REPO/pulls/$PR_NUMBER/reviews" --jq '.[]' > "$TMP_REVIEWS" || {
    echo "Error: PRレビューサマリの取得に失敗しました (PR番号: $PR_NUMBER)" >&2
    exit 1
}
gh api --paginate "repos/$OWNER/$REPO/issues/$PR_NUMBER/comments" --jq '.[]' > "$TMP_ISSUE" || {
    echo "Error: PR会話コメントの取得に失敗しました (PR番号: $PR_NUMBER)" >&2
    exit 1
}

# Python で Markdown に変換して標準出力へ表示
export _PR_NUMBER="$PR_NUMBER"
export _TMP_INLINE="$TMP_INLINE"
export _TMP_REVIEWS="$TMP_REVIEWS"
export _TMP_ISSUE="$TMP_ISSUE"
python3 << 'PYEOF'
import json
import os

pr_number = os.environ["_PR_NUMBER"]
tmp_inline = os.environ["_TMP_INLINE"]
tmp_reviews = os.environ["_TMP_REVIEWS"]
tmp_issue = os.environ["_TMP_ISSUE"]


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


inline_comments = load_jsonl(tmp_inline)
reviews = load_jsonl(tmp_reviews)
issue_comments = load_jsonl(tmp_issue)

FENCE = chr(96) * 3
lines = []
lines.append(f"# PR #{pr_number} レビューコメント")
lines.append("")
lines.append("| 種別 | 件数 |")
lines.append("|---|---:|")
lines.append(f"| インラインレビューコメント | {len(inline_comments)} |")
lines.append(f"| レビューサマリ | {len(reviews)} |")
lines.append(f"| PR会話コメント | {len(issue_comments)} |")
lines.append("")
lines.append("---")
lines.append("")

lines.append("## インラインレビューコメント")
lines.append("")
if not inline_comments:
    lines.append("インラインレビューコメントはありません。")
    lines.append("")
else:
    for i, c in enumerate(inline_comments, 1):
        line_num = c.get("line") or c.get("original_line")
        start_line = c.get("start_line") or c.get("original_start_line")
        line_range = (
            f"L{start_line}-L{line_num}"
            if start_line and start_line != line_num
            else f"L{line_num}"
        )
        lines.append(f"### {i}. `{c.get('path')}` ({line_range})")
        lines.append("")
        lines.append(f"**投稿者**: {c['user']['login']} | **投稿日時**: {c.get('created_at')}")
        lines.append("")
        lines.append(FENCE + "diff")
        lines.append(c.get("diff_hunk") or "")
        lines.append(FENCE)
        lines.append("")
        lines.append(c.get("body") or "")
        lines.append("")

lines.append("---")
lines.append("")
lines.append("## レビューサマリ")
lines.append("")
if not reviews:
    lines.append("レビューサマリはありません。")
    lines.append("")
else:
    for i, r in enumerate(reviews, 1):
        submitted_at = r.get("submitted_at") or r.get("created_at")
        commit_id = r.get("commit_id")
        short_commit = commit_id[:8] if commit_id else ""
        body = r.get("body") or "本文なし"
        lines.append(f"### {i}. {r['user']['login']} / {r.get('state')}")
        lines.append("")
        lines.append(f"**投稿日時**: {submitted_at} | **commit**: `{short_commit}`")
        lines.append("")
        lines.append(body)
        lines.append("")

lines.append("---")
lines.append("")
lines.append("## PR会話コメント")
lines.append("")
if not issue_comments:
    lines.append("PR会話コメントはありません。")
    lines.append("")
else:
    for i, c in enumerate(issue_comments, 1):
        lines.append(f"### {i}. {c['user']['login']}")
        lines.append("")
        lines.append(f"**投稿日時**: {c.get('created_at')}")
        lines.append("")
        lines.append(c.get("body") or "")
        lines.append("")

print("\n".join(lines))
PYEOF
