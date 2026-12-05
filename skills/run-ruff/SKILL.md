---
name: run-ruff
description: >-
  ruffリンターを実行するスキル。Pythonファイルの実装・修正後に
  コードスタイル・docstring・import順序の問題を検出するために使用する。mypyと合わせて
  静的解析の一環として実行すること。「ruffを実行して」「リントして」「静的解析して」
  「importの順番を確認して」などの指示があったとき、またはPythonコードを書いた後の
  品質チェック時に使用する。flake8・isort・darglintはこのスキルが置き換えたので実行しない。
---

# ruff実行

Pythonファイルに対してruffを実行し、コードスタイル（E/W）、未使用変数等（F）、命名規則（N）、
docstring（D）、import順序（I）、docstringと実装の整合（DOC）の問題を検出する。

設定はリポジトリルートの `pyproject.toml` にあるので、コマンドにオプションを並べる必要はない。
ruffは対象ファイルから上へ辿って設定を探すため、`src` 配下から実行してもルートの設定が効く。

```bash
ruff check {file_path}
```

ディレクトリ指定でもよい。`__init__.py` も対象に含めること。

```bash
ruff check src/ test/
```

自動修正可能な指摘は `--fix` で修正できる。適用後は必ず差分を確認すること。

```bash
ruff check --fix {file_path}
```

## CIと同じ判定である

CIも同じ `pyproject.toml` を使って同じルールで検査する。ローカルで0件ならCIも0件になる。
CI用のコマンドは次のとおり。

```bash
ruff check src/ test/ --config=pyproject.toml --output-format=github --statistics
```

## blackは置き換えていない

**`ruff format` を使ってはならない。** blackと整形結果が一致しない。整形は従来どおりblack
（VSCodeの保存時フォーマット、または `black --line-length=100`）で行う。

ruffが担当するのはリントのみ。

## 有効にしているルール

| コード | 内容 | 置き換え元 |
| --- | --- | --- |
| E, W | pycodestyle | flake8 |
| F | pyflakes | flake8 |
| N | pep8-naming | flake8 + pep8-naming |
| D | pydocstyle（googleスタイル） | flake8 + flake8-docstrings |
| I | isort | isort |
| DOC | pydoclint | darglint |

## ignoreしているルールの理由

| コード | 内容 | ignore理由 |
| --- | --- | --- |
| E203 | `:` の前のスペース | Black互換のため |
| D105 | マジックメソッドのdocstring | 不要なため |
| D107 | `__init__` のdocstring | 不要なため |
| D403 | docstring先頭の大文字化 | 日本語docstringのため不要 |
| D415 | docstring末尾のピリオド | 日本語docstringのため不要 |
| DOC201 | Returns未記載 | 自明な場合は省略可のため（旧DAR201） |
| DOC502 | 実際には送出しない例外の記載 | 呼び出し先の例外を書く場合があるため（旧DAR101/DAR402） |

W503（改行が演算子の前）はruffに存在しない。flake8がBlack互換のためにignoreしていた
ルールで、ruffは既定でそう振る舞う。

ANN101/ANN204/ANN401はflake8-annotations由来だが、旧設定の `--select=E,W,F,N,D` には
ANNが含まれておらず有効化されていなかったため、移行時に引き継いでいない。

## E501（行の長さ）の数え方が変わっている

**ruffは表示幅で列を数え、pycodestyleは文字数で数える。** 日本語のdocstring・コメントは
全角1文字が2列になるため、flake8が通していた行をruffが落とすことがある。

これは仕様どおりの挙動で、無効化していない。指摘されたら折り返すこと。

## `# flake8: noqa: E402` の扱い

`sys.path.append` を挟むためにファイル冒頭へ `# flake8: noqa: E402` を置いているモジュールが
ある。ruffはこれを **E402のみのファイル単位除外** として正しく解釈するため、そのまま残して
よい（flake8はコード指定を無視してファイル全体をスキップしていた）。

新しく書く場合は `# ruff: noqa: E402` を使うこと。

## preview機能を有効にしている理由

DOCルール（pydoclint相当）がpreview扱いのため、`pyproject.toml` の `[tool.ruff]` で
`preview = true` にしている。
挙動がバージョン間で変わりうるので、`pyproject.toml` の `[dependency-groups]` の `lint` で
ruffのバージョンを固定し、`uv.lock` で解決結果まで固定している。
**バージョンを上げるときは `uv lock` を再実行し、`uv.lock` もコミットすること。**
