"""文章に用語表の禁止用語が含まれていないかを検査する.

禁止用語は、このスキルの SKILL.md にある用語表から読み込む。
禁止用語の列に「（単独）」と書かれた用語は、前後の字と結び付いて1語になっている場合を許可する。
漢字、カタカナ、英数字のどれかが直前か直後に隣接していれば、1語になっているとみなす。
それ以外の用語は、例外的に許可する用法の列に「」で挙げた表現の一部として現れる場合だけ許可する。

コードブロック、インラインコード、「」で囲んだ範囲は検査しない。
「」は用語そのものに言及するときに使うためである。

使い方:
    python check_yougo.py <ファイル>...
    python check_yougo.py < 文章.txt

ファイルを指定しない場合と `-` を指定した場合は標準入力を検査する。
禁止用語が見つかった場合は終了コード1で終わる。
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SKILL_PATH = Path(__file__).resolve().parent.parent / "SKILL.md"
BANNED_COLUMN = "禁止用語"
REPLACEMENT_COLUMN = "使う用語"
EXCEPTION_COLUMN = "例外的に許可する用法"
STANDALONE_MARK = "（単独）"

QUOTED = re.compile(r"「([^「」]*)」")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`+[^`]*`+")
COMPOUND_CHAR = re.compile(r"[\u4e00-\u9fff\u3005\u30a0-\u30ffA-Za-z0-9Ａ-Ｚａ-ｚ０-９]")
BR = re.compile(r"<br\s*/?>")


@dataclass(frozen=True)
class Rule:
    """用語表の1行.

    Attributes:
        term (str): 禁止用語
        standalone_only (bool): 単独で使う場合だけ禁止するか
        replacements (list[str]): 代わりに使う用語
        exceptions (list[str]): 例外的に許可する表現
    """

    term: str
    standalone_only: bool
    replacements: list[str]
    exceptions: list[str]


@dataclass(frozen=True)
class Violation:
    """禁止用語の検出結果.

    Attributes:
        line_number (int): 行番号（1始まり）
        column (int): 列番号（1始まり）
        line (str): 検出した行
        rule (Rule): 違反した規則
    """

    line_number: int
    column: int
    line: str
    rule: Rule


def split_row(line: str) -> list[str]:
    """表の1行をセルに分ける.

    Args:
        line (str): Markdownの表の1行

    Returns:
        list[str]: 前後の空白を除いたセル
    """
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def load_rules(skill_path: Path) -> list[Rule]:
    """SKILL.md の用語表から規則を読み込む.

    Args:
        skill_path (Path): SKILL.md のパス

    Returns:
        list[Rule]: 用語表の各行の規則

    Raises:
        ValueError: 用語表が見つからない場合、または禁止用語のセルに「」で囲んだ用語がない場合
    """
    lines = skill_path.read_text(encoding="utf-8").splitlines()
    header_index = next(
        (i for i, line in enumerate(lines) if line.lstrip().startswith("|") and BANNED_COLUMN in line),
        None,
    )
    if header_index is None:
        raise ValueError(f"{skill_path} に「{BANNED_COLUMN}」列を持つ表がない")

    header = split_row(lines[header_index])
    banned_col = header.index(BANNED_COLUMN)
    replacement_col = header.index(REPLACEMENT_COLUMN)
    exception_col = header.index(EXCEPTION_COLUMN)

    rules = []
    for line in lines[header_index + 2 :]:
        if not line.lstrip().startswith("|"):
            break
        cells = split_row(line)
        banned_cell = cells[banned_col]
        quoted = QUOTED.search(banned_cell)
        if quoted is None:
            raise ValueError(f"禁止用語を「」で囲んでいない: {banned_cell}")
        rules.append(
            Rule(
                term=quoted.group(1),
                standalone_only=STANDALONE_MARK in banned_cell,
                replacements=[r.strip() for r in BR.split(cells[replacement_col]) if r.strip()],
                exceptions=QUOTED.findall(cells[exception_col]),
            )
        )
    return rules


def mask(text: str, pattern: re.Pattern[str]) -> str:
    """パターンに一致した範囲を、位置を保ったまま空白で塗りつぶす.

    Args:
        text (str): 対象の文字列
        pattern (re.Pattern[str]): 塗りつぶす範囲のパターン

    Returns:
        str: 塗りつぶした文字列
    """
    return pattern.sub(lambda m: " " * len(m.group(0)), text)


def is_compound(text: str, start: int, end: int) -> bool:
    """text[start:end] が前後の字と結び付いて1語になっているかを判定する.

    Args:
        text (str): 対象の行
        start (int): 用語の開始位置
        end (int): 用語の終了位置

    Returns:
        bool: 直前か直後に漢字、カタカナ、英数字が隣接していれば True
    """
    before = text[start - 1] if start > 0 else ""
    after = text[end] if end < len(text) else ""
    return bool(COMPOUND_CHAR.fullmatch(before) or COMPOUND_CHAR.fullmatch(after))


def is_excepted(text: str, start: int, rule: Rule) -> bool:
    """位置 start の用語が、例外的に許可する表現の一部かを判定する.

    Args:
        text (str): 対象の行
        start (int): 用語の開始位置
        rule (Rule): 規則

    Returns:
        bool: 許可する表現の一部であれば True
    """
    for phrase in rule.exceptions:
        for match in re.finditer(re.escape(phrase), text):
            offset = phrase.find(rule.term)
            while offset != -1:
                if match.start() + offset == start:
                    return True
                offset = phrase.find(rule.term, offset + 1)
    return False


def check(text: str, rules: list[Rule]) -> list[Violation]:
    """文章から禁止用語を探す.

    Args:
        text (str): 検査する文章
        rules (list[Rule]): 用語表の規則

    Returns:
        list[Violation]: 検出した禁止用語
    """
    violations = []
    in_fence = False
    for line_number, line in enumerate(text.splitlines(), start=1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        target = mask(mask(line, INLINE_CODE), QUOTED)
        for rule in rules:
            for match in re.finditer(re.escape(rule.term), target):
                start, end = match.span()
                if rule.standalone_only:
                    allowed = is_compound(target, start, end)
                else:
                    allowed = is_excepted(target, start, rule)
                if not allowed:
                    violations.append(Violation(line_number, start + 1, line, rule))
    return violations


def main() -> int:
    """コマンドライン引数で指定された文章を検査する.

    Returns:
        int: 禁止用語がなければ0、あれば1
    """
    parser = argparse.ArgumentParser(description="文章に用語表の禁止用語が含まれていないかを検査する")
    parser.add_argument("files", nargs="*", help="検査するファイル。省略するか - を指定すると標準入力を検査する")
    args = parser.parse_args()

    rules = load_rules(SKILL_PATH)
    sources = args.files or ["-"]
    found = False
    for source in sources:
        if source == "-":
            name, text = "<stdin>", sys.stdin.read()
        else:
            name, text = source, Path(source).read_text(encoding="utf-8")
        for v in check(text, rules):
            found = True
            replacements = "、".join(v.rule.replacements)
            print(f"{name}:{v.line_number}:{v.column}: 「{v.rule.term}」→ {replacements}")
            print(f"    {v.line.strip()}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
