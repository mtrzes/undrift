"""Markdown to a flat list of blocks (R41), the one model every check reads. Pure: text in, values out."""

import re
from collections import namedtuple

Block = namedtuple("Block", "kind line level n text plain")

HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]+|$)(.*)")
CLOSING_HASHES = re.compile(r"(?:^|[ \t]+)#+[ \t]*$")
ITEM = re.compile(r"( *)([-*+]|(\d{1,9})[.)])(?:[ \t]+(.*)|$)")
QUOTE = re.compile(r"^( {0,3})(?:> {0,3})*> ?")  # the indent stays, so a quote inside an item still belongs to it
FENCE = re.compile(r" *(`{3,}(?!.*`)|~{3,})")  # a backtick fence's info string holds no backtick
DELIMITER_ROW = re.compile(r"\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?")
CELL_EDGE = re.compile(r"(?<!\\)\|")
CODE_SPAN = re.compile(r"(`+)(.+?)\1")
STASHED = re.compile(r"\x00(\d+)\x01")
INLINE = (
    # An image keeps its alt text, then a link its label: in that order, a linked image leaves its alt text.
    (re.compile(r"!\[([^\]]*)\]\((?:[^()]|\([^()]*\))*\)"), r"\1"),
    (re.compile(r"\[([^\]]*)\]\((?:[^()]|\([^()]*\))*\)"), r"\1"),
    (re.compile(r"<([A-Za-z][\w+.-]{1,31}:[^<>\s]*|[^<>\s@]+@[^<>\s]+)>"), r"\1"),
    # A marker counts as emphasis only next to a non-space, so "2 * 3" keeps its asterisk.
    (re.compile(r"(?<!\\)(?:\*+|~~)(?=\S)|(?<=\S)(?<!\\)(?:\*+|~~)"), ""),
    # An underscore run is emphasis only at a word edge, so snake_case and max_retries keep theirs.
    (re.compile(r"(?<![\w\\])_+(?=\S)|(?<=\S)(?<!\\)_+(?!\w)"), ""),
    (re.compile(r"\\([!-/:-@\[-`{-~])"), r"\1"),
)


def parse(text):
    blocks, lists, para, fence = [], [], None, None
    # lists holds the open lists, outermost first: [marker indent, content indent, marker character, current n].

    def close():
        nonlocal para
        if para:
            # A hard line break (two trailing spaces or a backslash) reflows like any other line break.
            blocks.append(_block(*para[:4], " ".join(part.removesuffix("\\") for part in para[4])))
        para = None

    def depth(indent):
        # A block at a list's depth or shallower ends that list; one indented into an item belongs to it.
        while lists and indent < lists[-1][1]:
            lists.pop()
        return len(lists) + 1 if lists else 0

    for number, raw in enumerate(text.split("\n"), 1):
        line = raw.removesuffix("\r").expandtabs(4)
        # Quote markers go before the line is read, except in a fence an unquoted line opened: there they are code.
        line, quoted = QUOTE.subn(r"\1", line) if not fence or fence[5] else (line, 0)
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if fence:
            mark, start, level, fence_indent, body = fence[:5]
            if stripped.startswith(mark) and not stripped.strip(mark[0]):
                blocks.append(_code(start, level, body))
                fence = None
            else:
                body.append(line[min(indent, fence_indent) :].rstrip())
            continue
        if not stripped:
            close()
            continue
        heading, item, opener = HEADING.match(line), ITEM.match(line), FENCE.match(line)
        if item:
            outer = len(lists)
            while outer and indent < lists[outer - 1][0]:
                outer -= 1
            sibling = outer and indent < lists[outer - 1][1] and lists[outer - 1][2] == item[2][-1]
            # CommonMark: only a bullet or "1." starts a list in an open paragraph, so "2024. Since" continues it,
            # unless the line sits left of the open item's text: then it is outside that paragraph's item.
            if para and item[3] and int(item[3]) != 1 and not (lists and indent < lists[-1][1]):
                item = None
        if heading:
            close()
            lists.clear()
            blocks.append(_block("heading", number, len(heading[1]), None, CLOSING_HASHES.sub("", heading[2])))
        elif opener:
            close()
            fence = [opener[1], number, depth(indent), indent, [], quoted]
        elif item:
            close()
            del lists[outer:]
            content = item.start(4) if item[4] is not None else item.end(2) + 1
            if sibling:
                top = lists[-1]
                top[1] = content
                if top[3] is not None:
                    top[3] += 1  # CommonMark: later items count by position, whatever digits they carry
            else:
                if lists and indent < lists[-1][1]:
                    lists.pop()  # another marker at the same depth starts a new list
                lists.append([indent, content, item[2][-1], item[3] and int(item[3])])
            para = ["item", number, len(lists), lists[-1][3], [(item[4] or "").strip()]]
        elif stripped.startswith("|"):
            close()
            level = depth(indent)
            if not DELIMITER_ROW.fullmatch(stripped):
                blocks.append(_block("row", number, level, None, _cells(stripped)))
        elif para:
            para[4].append(stripped)
        else:
            para = ["para", number, depth(indent), None, [stripped]]
    close()
    if fence:
        blocks.append(_code(fence[1], fence[2], fence[4]))
    return blocks


def sections(blocks, heading):
    wanted = " ".join(heading.split()).casefold()
    return [
        blocks[i : extent(blocks, i)]
        for i, block in enumerate(blocks)
        if block.kind == "heading" and block.plain.casefold() == wanted
    ]


def extent(blocks, i):
    head = blocks[i]
    for j, block in enumerate(blocks[i + 1 :], i + 1):
        if head.kind == "heading":
            if block.kind == "heading" and block.level <= head.level:
                return j
        elif head.kind == "row" or block.kind == "heading" or block.level <= head.level:
            return j
    return len(blocks)


def canon(block):
    return f"{block.kind}: {block.text}"


def _block(kind, line, level, n, text):
    text = " ".join(text.split())
    return Block(kind, line, level, n, text, _plain(text))


def _code(line, level, body):
    text = "\n".join(body)
    return Block("text", line, level, None, text, text)


def _cells(row):
    cells = CELL_EDGE.split(row)[1:]
    if not cells[-1].strip():
        cells.pop()
    return " | ".join(cell.strip() for cell in cells)


def _plain(text):
    spans = []

    def stash(match):
        spans.append(match[2])
        return f"\x00{len(spans) - 1}\x01"

    # Code spans step aside while the inline rules run, so markup around them still goes and their content stays.
    text = CODE_SPAN.sub(stash, text)
    for pattern, replacement in INLINE:
        text = pattern.sub(replacement, text)
    return " ".join(STASHED.sub(lambda match: spans[int(match[1])], text).split())
