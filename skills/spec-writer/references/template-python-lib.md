<!--
spec-writer SPEC issue（[SPEC] {機能名}）本文テンプレート — Pythonライブラリ用。
issueタイトルがライブラリ名を担うため、本文の先頭にH1見出しは置かない。
-->

## 概要

{1〜3行で何をするライブラリか説明。リポジトリ名とパッケージ名も明記}

---

## 目的・背景

{なぜ作るか、どの課題を解決するか、既存ライブラリで補えない理由}

---

## ディレクトリ構成

{プロジェクトのライブラリ構成の規約に沿って、追加・変更するファイルのみ記載}

```
{リポジトリ名}/                       # ケバブケース（例: text-utils）
├── {パッケージ名}/                    # スネークケース（例: text_utils）
│   ├── __init__.py      # 公開API: {公開するクラス/関数名}
│   ├── {module}.py      # {説明}
│   └── ...
└── test/unit/{パッケージ名}/
    └── test_{module}.py
```

---

## 依存ライブラリ

{新規追加する依存のみ記載。pyproject.toml の [project.dependencies] に追加するもの}

| パッケージ | バージョン要件 | 用途 |
|-----------|-------------|------|
| `xxx`     | `>=1.0`     | ○○のため |

---

## {コンポーネント名}設計

{クラス・関数のシグネチャを型ヒント付きで記載。実装詳細ではなく「何を」に焦点}

### {クラス名 or モジュール名}

```python
from dataclasses import dataclass

@dataclass
class FooParams:
    n: int = 5

class FooBar:
    def method(self, arg: Type) -> ReturnType: ...
```

### 公開API（`__init__.py`）

```python
from .{module} import FooBar, FooParams

__all__ = ["FooBar", "FooParams"]
```

---

## エラーハンドリング方針

- {プロジェクトの `AGENTS.md` のコーディングルールに沿った、失敗時の扱い}
- ライブラリ固有の基底例外クラス `{ライブラリ名}Error(Exception)` を定義する
- {その他の例外ケースを列挙}

---

## 実装順序

1. `{パッケージ名}/params.py` — パラメータ・定数定義
2. `{パッケージ名}/{module}.py` — コアロジック
3. `{パッケージ名}/__init__.py` — 公開API整備
4. `test/unit/{パッケージ名}/test_{module}.py` — 単体テスト
