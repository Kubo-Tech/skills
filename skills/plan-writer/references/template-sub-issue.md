<!--
plan-writer サブissue（[PR#nn] {タイトル}）本文テンプレート。
親issue（[PLAN]）のサブissueとして紐付ける。
issueタイトルがPR番号とタイトルを担うため、本文の先頭にH1見出しは置かない。
-->

親issue: #{親issue番号}

**ブランチ名:** `feature/{kebab-case-title}` （起点: `{起点ブランチ}` / マージ先: `{マージ先}`）

**概要:** このPRで何を実現するか1〜2文で説明する。

**依存:** なし / PR#01（#{該当サブissue番号}）のマージ後

---

## 実装ファイル

- `path/to/file.py` — 変更内容の要約
- `test/unit/test_file.py` — テスト

## 作業内容

- [ ] タスク1
- [ ] タスク2
- [ ] 静的解析（ruff・mypy）
- [ ] セルフレビュー（code-review）

## 完了条件

- [ ] 完了条件1
- [ ] 完了条件2

---

PRを作成するときは本文に `Closes #{このissue番号}` を記載する。
