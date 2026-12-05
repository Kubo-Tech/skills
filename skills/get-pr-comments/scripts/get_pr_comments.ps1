param(
    [Parameter(Mandatory = $false)]
    [int]$PrNumber = 0
)

# コードページを UTF-8 に変更して文字化けを防止
chcp 65001 | Out-Null
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8

function Convert-JsonLines {
    param(
        [AllowNull()]
        [object]$RawLines
    )

    if ($null -eq $RawLines) {
        return @()
    }

    return @($RawLines | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | ForEach-Object { $_ | ConvertFrom-Json })
}

# リポジトリ情報を git remote から取得
$remoteUrl = git remote get-url origin 2>&1
if ($LASTEXITCODE -ne 0) {
    throw "git remote 'origin' が見つかりません"
}

# URL から owner/repo を解析（HTTPS・SSH 両対応）
if ([string]$remoteUrl -match 'github\.com[:/](.+)/(.+?)(?:\.git)?$') {
    $owner = $Matches[1]
    $repo  = $Matches[2]
} else {
    throw "GitHub リポジトリの URL を解析できませんでした: $remoteUrl"
}

# PR番号が未指定の場合は現在のブランチから自動検出
if ($PrNumber -eq 0) {
    $detected = gh pr view --json number --jq .number 2>&1
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($detected)) {
        throw "PR番号を自動検出できませんでした。-PrNumber パラメータで指定してください"
    }
    $PrNumber = [int]$detected
    if ($PrNumber -eq 0) {
        throw "PR番号が 0 です。-PrNumber パラメータで正しい番号を指定してください"
    }
}

# GitHub上のPRレビュー関連コメントは3系統に分かれる。
$inlineRawLines = gh api --paginate "repos/$owner/$repo/pulls/$PrNumber/comments" --jq '.[]'
if ($LASTEXITCODE -ne 0) {
    throw "PRインラインレビューコメントの取得に失敗しました (PR番号: $PrNumber)"
}
$reviewRawLines = gh api --paginate "repos/$owner/$repo/pulls/$PrNumber/reviews" --jq '.[]'
if ($LASTEXITCODE -ne 0) {
    throw "PRレビューサマリの取得に失敗しました (PR番号: $PrNumber)"
}
$issueRawLines = gh api --paginate "repos/$owner/$repo/issues/$PrNumber/comments" --jq '.[]'
if ($LASTEXITCODE -ne 0) {
    throw "PR会話コメントの取得に失敗しました (PR番号: $PrNumber)"
}

$inlineComments = Convert-JsonLines $inlineRawLines
$reviews = Convert-JsonLines $reviewRawLines
$issueComments = Convert-JsonLines $issueRawLines

# Markdown に変換
$lines = [System.Collections.Generic.List[string]]::new()
$lines.Add("# PR #${PrNumber} レビューコメント")
$lines.Add("")
$lines.Add("| 種別 | 件数 |")
$lines.Add("|---|---:|")
$lines.Add("| インラインレビューコメント | $($inlineComments.Count) |")
$lines.Add("| レビューサマリ | $($reviews.Count) |")
$lines.Add("| PR会話コメント | $($issueComments.Count) |")
$lines.Add("")
$lines.Add("---")
$lines.Add("")

$lines.Add("## インラインレビューコメント")
$lines.Add("")
if ($inlineComments.Count -eq 0) {
    $lines.Add("インラインレビューコメントはありません。")
    $lines.Add("")
} else {
    $i = 1
    foreach ($c in $inlineComments) {
        $lineNum   = if ($null -ne $c.line)       { $c.line }       else { $c.original_line }
        $startLine = if ($null -ne $c.start_line) { $c.start_line } else { $c.original_start_line }
        $lineRange = if ($null -ne $startLine -and $startLine -ne $lineNum) {
            "L${startLine}-L${lineNum}"
        } else {
            "L${lineNum}"
        }

        $lines.Add(('### {0}. `{1}` ({2})' -f $i, $c.path, $lineRange))
        $lines.Add("")
        $lines.Add("**投稿者**: $($c.user.login) | **投稿日時**: $($c.created_at)")
        $lines.Add("")
        $lines.Add('```diff')
        $lines.Add($c.diff_hunk)
        $lines.Add('```')
        $lines.Add("")
        $lines.Add($c.body)
        $lines.Add("")
        $i++
    }
}

$lines.Add("---")
$lines.Add("")
$lines.Add("## レビューサマリ")
$lines.Add("")
if ($reviews.Count -eq 0) {
    $lines.Add("レビューサマリはありません。")
    $lines.Add("")
} else {
    $i = 1
    foreach ($r in $reviews) {
        $submittedAt = if ($null -ne $r.submitted_at) { $r.submitted_at } else { $r.created_at }
        $commitId = if ($null -ne $r.commit_id -and $r.commit_id.Length -ge 8) { $r.commit_id.Substring(0, 8) } else { $r.commit_id }
        $body = if ([string]::IsNullOrWhiteSpace($r.body)) { "本文なし" } else { $r.body }

        $lines.Add("### $i. $($r.user.login) / $($r.state)")
        $lines.Add("")
        $lines.Add(('**投稿日時**: {0} | **commit**: `{1}`' -f $submittedAt, $commitId))
        $lines.Add("")
        $lines.Add($body)
        $lines.Add("")
        $i++
    }
}

$lines.Add("---")
$lines.Add("")
$lines.Add("## PR会話コメント")
$lines.Add("")
if ($issueComments.Count -eq 0) {
    $lines.Add("PR会話コメントはありません。")
    $lines.Add("")
} else {
    $i = 1
    foreach ($c in $issueComments) {
        $lines.Add("### $i. $($c.user.login)")
        $lines.Add("")
        $lines.Add("**投稿日時**: $($c.created_at)")
        $lines.Add("")
        $lines.Add($c.body)
        $lines.Add("")
        $i++
    }
}

$lines | Write-Output

