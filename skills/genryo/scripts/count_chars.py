"""書き直し前後の文章の、表示される文字数を数えて比べる.

Markdownとして表示したときに見える文字だけを数える。
空白と改行、見出しやリストの記号、表の区切り行と `|`、`<br>` などのHTMLタグ、
強調やインラインコードの記号、リンク先のURL、コードフェンスの行は数えない。
コードブロックの中身とインラインコードの中身は数える。

使い方:
    python count_chars.py <原文ファイル> [<書き直し後ファイル>] [--sections]

--sections を付けると、見出しで区切った節ごとの文字数も表示する。
"""

import argparse
import re
from pathlib import Path

FENCE = re.compile(r"^\s*(```|~~~)")
TABLE_DELIMITER = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
HORIZONTAL_RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
BLOCKQUOTE = re.compile(r"^\s*(?:>\s?)+")
INLINE_CODE = re.compile(r"`+([^`]*)`+")
IMAGE_OR_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
HTML_COMMENT = re.compile(r"<!--.*?-->")
HTML_TAG = re.compile(r"</?[A-Za-z][^<>]*>")
EMPHASIS = re.compile(r"\*\*|__|~~")
UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")


def visible_text(line: str) -> str:
    """コードブロック外の1行から、表示される文字列を取り出す.

    Args:
        line (str): Markdownの1行

    Returns:
        str: 表示される文字列
    """
    if TABLE_DELIMITER.match(line) or HORIZONTAL_RULE.match(line):
        return ""
    heading = HEADING.match(line)
    if heading:
        line = heading.group(2)
    line = BLOCKQUOTE.sub("", line)
    line = LIST_MARKER.sub("", line)
    code_spans: list[str] = []

    def protect(match: re.Match[str]) -> str:
        code_spans.append(match.group(1))
        return f"\x00{len(code_spans) - 1}\x00"

    line = INLINE_CODE.sub(protect, line)
    line = IMAGE_OR_LINK.sub(r"\1", line)
    line = HTML_COMMENT.sub("", line)
    line = HTML_TAG.sub("", line)
    line = EMPHASIS.sub("", line)
    if line.lstrip().startswith("|"):
        line = UNESCAPED_PIPE.sub("", line)
    return re.sub(r"\x00(\d+)\x00", lambda m: code_spans[int(m.group(1))], line)


def count_visible(text: str) -> int:
    """空白を除いた、表示される文字数を返す.

    Args:
        text (str): Markdownの文章

    Returns:
        int: 表示される文字数
    """
    return sum(count for _, count in count_sections(text))


def count_sections(text: str) -> list[tuple[str, int]]:
    """見出しで区切った節ごとに、表示される文字数を数える.

    見出しより前の部分は「(冒頭)」として数える。

    Args:
        text (str): Markdownの文章

    Returns:
        list[tuple[str, int]]: 見出しと文字数の組のリスト。文書内の順に並ぶ
    """
    sections: list[tuple[str, int]] = [("(冒頭)", 0)]
    in_code = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_code = not in_code
            continue
        if in_code:
            shown = line
        else:
            heading = HEADING.match(line)
            if heading:
                sections.append((line.strip(), 0))
            shown = visible_text(line)
        title, count = sections[-1]
        sections[-1] = (title, count + sum(1 for c in shown if not c.isspace()))
    if sections[0][1] == 0 and len(sections) > 1:
        sections.pop(0)
    return sections


def print_sections(before: list[tuple[str, int]], after: list[tuple[str, int]] | None) -> None:
    """節ごとの文字数を表示する.

    書き直し後がある場合は、見出しが同じ節どうしを並べる。

    Args:
        before (list[tuple[str, int]]): 原文の節ごとの文字数
        after (list[tuple[str, int]] | None): 書き直し後の節ごとの文字数
    """
    if after is None:
        for title, count in before:
            print(f"{count:>7}  {title}")
        return
    after_counts = dict(after)
    before_titles = {title for title, _ in before}
    for title, count in before:
        new = after_counts.get(title)
        shown = "削除" if new is None else f"{new:>7}"
        print(f"{count:>7} -> {shown}  {title}")
    for title, count in after:
        if title not in before_titles:
            print(f"{'追加':>7} -> {count:>7}  {title}")


def main() -> int:
    """引数のファイルの文字数を表示する.

    Returns:
        int: 終了コード
    """
    parser = argparse.ArgumentParser(description="表示される文字数を数える")
    parser.add_argument("before", type=Path, help="原文ファイル")
    parser.add_argument("after", type=Path, nargs="?", help="書き直し後ファイル")
    parser.add_argument("--sections", action="store_true", help="節ごとの文字数も表示する")
    args = parser.parse_args()

    before_text = args.before.read_text(encoding="utf-8")
    after_text = args.after.read_text(encoding="utf-8") if args.after else None

    if args.sections:
        print_sections(
            count_sections(before_text),
            count_sections(after_text) if after_text is not None else None,
        )
        print()

    before = count_visible(before_text)
    print(f"原文: {before}文字")
    if after_text is not None:
        after = count_visible(after_text)
        rate = (before - after) / before * 100 if before else 0.0
        print(f"書き直し後: {after}文字")
        print(f"削減: {before - after}文字 ({rate:.1f}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
