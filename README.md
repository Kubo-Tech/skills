# skills

個人用の汎用Agent Skills。
プロジェクトに依存しない開発手順とコーディング規約をまとめている。
プロジェクト固有のルールは、各プロジェクトの `AGENTS.md` に書く。

## 収録スキル

| スキル | 内容 |
| --- | --- |
| `spec-writer` | 開発仕様書を作成し、`[SPEC]` issueとして発行する |
| `plan-writer` | SPEC issueをPR単位に分解し、実装計画の親issueとサブissueを発行する |
| `auto-implement` | 実装計画issueに従い、実装からPR発行、セルフレビュー、マージまでを進める |
| `python-coding-rule` | Pythonのコーディング規約 |
| `pytest-coding-rule` | pytestのコーディング規約 |
| `run-ruff` | ruffでリントする |
| `run-mypy` | mypyで型チェックする |
| `code-review` | ブランチ間・コミット間の差分をレビューする |
| `create-pr-review` | PRを発行し、Copilot・Codexにレビューを依頼する |
| `pr-description` | PR説明文を作成する |
| `md-writing` | マークダウンの書式ルール |
| `sakubun` | 『理科系の作文技術』をもとに、伝わる仕事の文章を書く |
| `genryo` | 情報量を保ったまま文字数を減らし、冗長さを除く |
| `yougo` | 日本語の文章で使う用語と禁止する用語を定める |
| `get-pr-comments` | PRのレビューコメントを取得する |
| `fix-pr-comments` | PRのレビューコメントに対応してコミットする |

`spec-writer` は外部スキルの `grill-with-docs` を、`code-review` は `sanitize-artifacts` を参照する。
使う場合はあわせて導入する。

## 導入方法

[skills CLI](https://github.com/vercel-labs/skills)で導入する。

```bash
# すべてのスキルを導入する
npx skills add Kubo-Tech/skills --skill '*'

# 一部のスキルだけ導入する
npx skills add Kubo-Tech/skills --skill code-review --skill pr-description
```

プロジェクトに導入した場合、取得元とコミットはプロジェクトの `skills-lock.json` に記録される。
`npx skills update -p` で、このリポジトリの最新コミットへ更新できる。

## プロジェクトの AGENTS.md に書くこと

スキルは次の内容をプロジェクトの `AGENTS.md` から読み取る。
定めがない場合は、各スキルに書かれた既定の動作になる。

- issue・PRの発行先リポジトリ
- ブランチ運用（起点ブランチとマージ先）
- 実装対象のパスごとに参照するスキル
- コーディングルール
