---
name: python-coding-rule
description: >-
  Pythonコードを書くときのコーディング規約。新しいPythonファイルの作成、既存コードの修正、関数やクラスの追加、リファクタリングなど、Pythonコードを生成・編集するすべての場面で使用する。
  docstringの書き方、型アノテーション、命名規則、コード構成に迷ったときもこのスキルを参照すること。
---

# Pythonコーディング規約

Pythonコードは、PEP8とGoogle Styleをベースにしたルールで統一する。
Black（フォーマッタ）、ruff（リンタ・import順序チェック）、mypy（型チェッカー）で自動検査されるため、これらのツールを通過するコードを書くことがゴールになる。

## コードスタイル

### フォーマット

- **1行の長さ: 100列**（Blackが自動整形する）
- **インデント: 4スペース**（Blackが自動整形する）
- **文字列リテラル: ダブルクォート `""`**（Blackが自動整形する）
- どうしても100列に収まらない行は末尾に `# noqa: E501` を付けて例外とする

「文字数」ではなく「表示幅の列数」で数える。
ruffは全角文字を2列として数えるため、日本語のコメント・docstringは半角の半分程度しか入らない。
インデントや `#`、引用符も列数に含まれるので、日本語部分に一律の文字数上限はない。
端末上の見た目の横幅が基準であり、これは人間が読める横幅そのものである。
詳細は run-ruff スキルを参照。

### コード構成

モジュールやクラス内では、外部から呼ばれる関数（public）を上に、内部でしか使わない関数（private）を下に配置する。読み手がファイルを上から読んだときに、まずAPIの全体像が見えるようにするため。

```python
# good: publicが上、privateが下
class RacePredictor:
    def predict(self, race_id: str) -> PredictResult:
        """レース予測を実行"""
        features = self._extract_features(race_id)
        return self._run_model(features)

    def _extract_features(self, race_id: str) -> dict[str, float]:
        """特徴量を抽出"""
        ...

    def _run_model(self, features: dict[str, float]) -> PredictResult:
        """モデルを実行"""
        ...
```

privateな関数・メソッドには先頭にアンダースコアを付ける。別のファイルからimportされない関数は `_function()` のように書く。

### エントリーポイント

実行ファイルには `if __name__ == "__main__":` ガードを付ける。モジュールとして import されたときに意図せず処理が走るのを防ぐため。

```python
"""日次の集計処理を実行する"""

import argparse
import asyncio

from app.aggregate import run_daily_aggregation


async def main() -> None:
    """メイン関数"""
    parser = argparse.ArgumentParser(description="日次集計スクリプト")
    parser.add_argument("--skip", type=bool, default=False)
    args = parser.parse_args()
    await run_daily_aggregation(skip_existing=args.skip)


if __name__ == "__main__":
    asyncio.run(main())
```

### 変数名

1文字変数は意図が読めないため原則禁止。ただし以下は慣習として許容する:
- ループカウンタの `i`, `j`
- 例外オブジェクトの `e`
- ファイルオブジェクトの `f`

### ログ

print文やログの出力メッセージは日本語で書く。プロジェクトの利用者が日本語話者であるため。

```python
# good
print("予測が完了しました")

# bad
print("Prediction completed")
```

---

## 型アノテーション

mypyが厳格モードで型チェックを行うため、すべての関数の引数・戻り値に型アノテーションが必須。型なしで書くとCIが通らない。

### 基本ルール

`typing` モジュールの古い型ヒント（`Dict`, `List`, `Tuple`, `Optional`, `Union`）は使わない。Python 3.10+のビルトイン型とユニオン構文 `|` を使う。

```python
# good
def get_scores(race_ids: list[str]) -> dict[str, float]:
    ...

def find_horse(name: str) -> Horse | None:
    ...

# bad — typingの古い型を使っている
from typing import Dict, List, Optional

def get_scores(race_ids: List[str]) -> Dict[str, float]:
    ...

def find_horse(name: str) -> Optional[Horse]:
    ...
```

### コンテナ型の中身

`list`, `dict`, `tuple` などのコンテナ型には中身の型を指定する。素の `list` や `dict` はmypyに怒られる。

```python
# good
scores: list[int] = [1, 2, 3]
mapping: dict[str, float] = {"win_rate": 0.35}
result: tuple[str, int] = ("ディープインパクト", 1)

# bad — 中身の型がない
scores: list = [1, 2, 3]
mapping: dict = {"win_rate": 0.35}
```

`Any` など `typing` でしか提供されていない型はそのまま使ってよい。

---

## Docstring

Google スタイルのdocstringを採用している。ruffのDルール（pydocstyle）でチェックされるため、フォーマットが正確でないと警告が出る。

### 重要な制約

- **概要は1行目に書く**（2行目に書くとD212違反になる）
- **docstringの直後に空行を入れない**（関数本体がすぐ始まる）
- **tupleの戻り値はReturnsで要素ごとに分けて書く**（まとめると可読性が下がる）
- **raiseする例外はRaisesセクションに書く**（書かないとDAR401警告が出る）
- 概要だけで内容が自明なら、ArgsやReturnsは省略してよい

### モジュール

```python
"""レース予測に使うユーティリティ関数をまとめたモジュール

レースデータの変換、フィルタリングなどの共通処理を提供する
"""

import pandas as pd
```

モジュールdocstringの後には1行空けてからimport文を書く。

### クラス

```python
class RaceData:
    """レースの基本情報を保持するデータクラス

    Attributes:
        race_id (str): レースID
        race_name (str): レース名
        distance (int): 距離（メートル）
    """

    race_id: str
    race_name: str
    distance: int
```

クラスdocstringの後には1行空けてからクラスの内容を書く。

### 関数

```python
# good
def convert_time(time_str: str) -> tuple[int, float]:
    """タイム文字列を分と秒に分解する

    "1:23.4" のようなタイム文字列をパースして分と秒に分ける。
    コロンがない場合は0分として扱う。

    Args:
        time_str (str): タイムの文字列（例: "1:23.4", "12.5"）

    Returns:
        int: 分
        float: 秒

    Raises:
        ValueError: タイム文字列のフォーマットが不正な場合
    """
    if ":" in time_str:
        parts = time_str.split(":")
        return int(parts[0]), float(parts[1])
    return 0, float(time_str)
```

```python
# bad — よくある間違いのパターン
def convert_time(time_str: str) -> tuple[int, float]:
    """
    タイム文字列を分と秒に分解する  # NG: 概要が2行目にある（D212）

    Args:
        time_str (str): タイムの文字列

    Returns:
        tuple[int, float]: 分と秒  # NG: tupleを1行にまとめている
    """

    # NG: docstring直後に空行がある
    parts = time_str.split(":")
```

### その他のDocstringセクション

| セクション | 用途 |
|------------|------|
| Args       | 引数の説明 |
| Returns    | 戻り値の説明 |
| Yields     | ジェネレータのyield値の説明 |
| Raises     | 発生しうる例外の説明 |
| Examples   | 使用例 |
| Note       | 特筆事項 |

---

## 命名規則

PEP8の命名規則に準拠する。ruffのNルール（pep8-naming）でチェックされる。

| 対象 | 規則 | 例 |
|---|---|---|
| 変数・引数 | snake_case | `user_id`, `race_count` |
| 関数・メソッド | snake_case | `calculate_score()`, `get_value()` |
| クラス | PascalCase | `RacePredictor`, `HorseData` |
| 定数 | UPPER_SNAKE_CASE | `MAX_RETRY_COUNT`, `DEFAULT_TIMEOUT` |
| モジュール | snake_case | `race_utils.py`, `data_loader.py` |
| パッケージ | snake_case | `modules/`, `libs/` |
| 例外クラス | PascalCase + Error | `ValidationError`, `DataNotFoundError` |

## classの設計

メンバ変数を持たないclassはclassである意味がないので、通常の関数にするかメンバ変数を持たせる設計に変更すること。  
コンストラクタで何も処理しないclassも意味がないので設計変更すること。

```python
# Good
class MyClass:
    def __init__(self, message):
        self.message = message

    def my_method(self):
        return self.message

# Bad
class MyClass:
    def my_method(self):
        return "Hello, World!"

```

selfを参照しないメソッドはメソッドにする意味がないので通常の関数にすること。

```python
# Good
def my_function(message):
    return message

# Bad
class MyClass:
    def my_method(self, message):
        return message
```

## 1行文字数との戦い方

フォーマッタによる1行の文字数制限のせいでコードが意図しない形に整形され可読性が下がる場合がある。  
以下の方法で対策して字数制限を守りながら可読性を向上させよう  

### 後ろにコメントを付けたせいで改行されたとき

コメントを上の行にずらそう

例：

```python
common_columns = [
    col for col in SUPPORTED_COLUMNS if col in race_basic_columns
]  # 重複するリストを取得
```

↓

```python
# 重複するリストを取得
common_columns = [col for col in SUPPORTED_COLUMNS if col in race_basic_columns]
```

### 引数の文字数が長くて改行されたとき

引数を変数にしよう

```python
race_info_df[str_remove] = int(
        re.search(r"\d+", race_info_df[str_remove].iloc[0]).group()
    )
```

↓

```python
num = re.search(r"\d+", race_info_df[str_remove].iloc[0]).group()
race_info_df[str_remove] = int(num)
```

まだ足りなければ、複数の引数をまとめて変数にしよう

```python
suitable_path = io.gene_suitable_path(
    race_id, self.target, self.include_rate_flag, self.param
)
```

↓

```python
args = (race_id, self.target, self.include_rate_flag, self.param)
suitable_path = io.gene_suitable_path(*args)
```

### リスト内包表記が改行されたとき

リスト内包表記はforループを使わずに1行でシンプルに書けることが利点だが、改行されてしまうと非常に見にくい  
大人しくforループを使おう

```python
rate_before_list = [
    env.expose(
        rate_dict.get(
            row[target_index], trueskill.Rating(mu=param.MU, sigma=param.SIGMA)
        )
    )
    for row in Rating_df_calc_before.values
]  # レース前レート（初登場は初期値）
```

↓

```python
# デフォルトレーティングを定義（初登場時用）
default_rating = trueskill.Rating(mu=param.MU, sigma=param.SIGMA)
# レース前レート（初登場は初期値）
rate_before_list = []
for row in rating_df_calc_before.values:
    # 辞書から対象のレートを取得、なければデフォルト値を使用
    current_rating = rate_dict.get(row[target_index], default_rating)
    # 実際のレート値に変換
    rate_before = env.expose(current_rating)
    rate_before_list.append(rate_before)
```

全体の行数は増えたが、このほうが見やすい

## logger

`logging.Logger` の使い方を統一する。

### 外部から注入できる形にする

クラスはコンストラクタで `logger: logging.Logger | None = None` として受け取り、`None` の場合は `logging.getLogger(__name__)` でフォールバックする。呼び出し元がロガーを差し替えられるようにするため。

```python
import logging

class RaceListScraper:
    def __init__(
        self,
        year: int,
        logger: logging.Logger | None = None,
    ) -> None:
        self._logger = logger or logging.getLogger(__name__)
```

```python
# good: ロガーを注入する
logger = logging.getLogger("my_app")
scraper = RaceListScraper(year=2025, logger=logger)

# good: 省略すれば __name__ ベースのロガーが使われる
scraper = RaceListScraper(year=2025)
```

### 子クラス・子コンポーネントへ渡すときは getChild する

あるクラスが別のクラスを内部で生成する際は、`logger.getChild(name)` で子ロガーを作って渡す。ログのツリー構造が維持され、呼び出し元で一括してログレベルを制御できるようになる。

```python
class DataInterface:
    def __init__(self, provider: str, logger: logging.Logger | None = None) -> None:
        self._logger = logger or logging.getLogger(__name__)
        provider_logger = self._logger.getChild(provider)  # 子ロガーを生成して渡す
        self._provider = _create_provider(provider, provider_logger)
```

### raise する直前に logger.error を出力する

例外を raise する直前に、同じ内容を `self._logger.error(...)` で出力する。例外が上位でキャッチされてログに出なかった場合でも、エラーの発生箇所が追跡できるようにするため。

```python
# good
try:
    html = self.session.get(url, timeout=self.config.request_timeout)
    html.raise_for_status()
except requests.exceptions.HTTPError as exc:
    self._logger.error("HTTPエラーが発生しました: %s", exc)
    raise NetworkError(f"HTTPエラーが発生しました: {exc}") from exc
except requests.exceptions.RequestException as exc:
    self._logger.error("ネットワークエラーが発生しました: %s", exc)
    raise NetworkError(f"ネットワークエラーが発生しました: {exc}") from exc
```

`logger.error` のメッセージと `raise` する例外のメッセージは同じ内容にする。

### 書式

ログのメッセージは `%` フォーマットで書く（f-string は使わない）。`logging` モジュールの遅延評価の仕組みを活かすため（ログレベルが低い場合に文字列が生成されない）。

```python
# good
self._logger.debug("レース基本情報を取得: race_code=%s", race_code)
self._logger.error("HTTPエラーが発生しました: %s", exc)

# bad — f-string を使っている
self._logger.debug(f"レース基本情報を取得: race_code={race_code}")
```

## 参考文献

- [[Pythonコーディング規約]PEP8を読み解く](https://qiita.com/simonritchie/items/bb06a7521ae6560738a7)
- [【Pythonコーディング規約】PEP 8 vs Google Style](https://qiita.com/hi-asano/items/f43ced224483ea1f62f4)
- [[Python] docstringのスタイルと書き方](https://qiita.com/flcn-x/items/393c6f1f1e1e5abec906)
- [イラストで理解するSOLID原則](https://qiita.com/baby-degu/items/d058a62f145235a0f007)
