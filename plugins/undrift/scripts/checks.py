"""The checks: a prepared register and parsed documents in, findings out (R18, R21). Pure: values in, values out."""

import difflib
from collections import namedtuple

import blocks
import register

Finding = namedtuple("Finding", "code severity entry doc line text note")
Match = namedtuple("Match", "index start end matched captured pattern")

SEVERITIES = ("error", "warning", "config")


def check(reg, docs):
    found = check_facts(reg, docs)
    found += check_copies(reg, docs)
    return sorted(found, key=lambda finding: (SEVERITIES.index(finding.severity), finding.doc, finding.line or 0))


def check_facts(reg, docs):
    found = []
    for fact in reg.get("fact", []):
        for alias in reg.get("documents", []):  # a copy's alias is a [[copy]] id, so copies are never scanned
            blocks = docs[alias]
            hits = occurrences(fact["pattern"], blocks)
            if fact.get("retired"):
                found += [_error("retired-back", fact, alias, blocks[hit.index], hit, "") for hit in hits]
                continue
            # A merged occurrence keeps only its first match, so the matches are read again unmerged: an occurrence is
            # a mismatch when any match that starts inside it captured another value, and the finding shows the first.
            wrong = [
                match
                for match in _matches(fact["pattern"], blocks)
                if register.capture(match.pattern, match.captured, reg)
                != register.capture(match.pattern, fact["value"], reg)
            ]
            for hit in hits:
                inside = [match for match in wrong if match.index == hit.index and hit.start <= match.start < hit.end]
                if inside:
                    value = f', captured "{inside[0].captured}", register value "{fact["value"]}"'
                    found.append(_error("fact-mismatch", fact, alias, blocks[hit.index], inside[0], value))
            minimum = fact.get("in", {}).get(alias, 0)
            if len(hits) < minimum:
                lines = list(dict.fromkeys(str(blocks[hit.index].line) for hit in hits))
                where = f" (line{'s' * (len(lines) > 1)} {', '.join(lines)})" if lines else ""
                note = f"{len(hits)} occurrence{'s' * (len(hits) != 1)}{where}, minimum {minimum}"
                found.append(Finding("fact-thin", "warning", fact["id"], alias, None, None, note))
    return found


def occurrences(patterns, blocks):
    found = []
    for hit in _matches(patterns, blocks):
        last = found[-1] if found else None
        if last and last.index == hit.index and hit.start < last.end:
            # Overlapping spans are one occurrence: it keeps the first match's capture and pattern, and covers both.
            end = max(last.end, hit.end)
            found[-1] = last._replace(end=end, matched=blocks[last.index].plain[last.start : end])
        else:
            found.append(hit)
    return found


def _matches(patterns, blocks):
    spans = (
        Match(index, match.start(), match.end(), match[0], match[pattern["rx"].groups], pattern)
        for pattern in patterns
        for index, block in enumerate(blocks)
        for match in pattern["rx"].finditer(block.plain)
    )
    # Sorted by block and span only, so equal spans keep the register's pattern order.
    return sorted(spans, key=lambda span: span[:3])


def _error(code, fact, alias, block, match, value):
    return Finding(code, "error", fact["id"], alias, block.line, block.text, f'matched "{match.matched}"{value}')


def check_copies(reg, docs):
    found = []
    for copy in reg.get("copy", []):
        source, held = _source(reg, copy, docs[copy["of"]]), docs[copy["id"]]
        if source is None:
            continue  # check_sections reports a section that is missing or ambiguous
        canons = [[_canon(copy, block) for block in side] for side in (source, held)]
        for tag, i, i_end, j, j_end in difflib.SequenceMatcher(None, *canons, autojunk=False).get_opcodes():
            if tag != "equal":
                # A source block has no line in the copy's file, so its finding carries the text alone.
                stale = [(None, block.text, f"only in the source ({block.kind})") for block in source[i:i_end]]
                stale += [(block.line, block.text, f"only in the copy ({block.kind})") for block in held[j:j_end]]
                found += [Finding("copy-stale", "error", copy["id"], copy["id"], *each) for each in stale]
    return found


def render(reg, texts, copy_id):
    copy = next((copy for copy in reg.get("copy", []) if copy["id"] == copy_id), None)
    if copy is None:
        raise register.ConfigError(f'"{copy_id}" is not a registered copy')
    text = texts[copy["of"]]
    if "section" not in copy:
        return text
    parsed = blocks.parse(text)
    section = _source(reg, copy, parsed)
    if section is None:
        raise register.ConfigError(f'{copy_id}: "{copy["of"]}" does not hold exactly one section "{copy["section"]}"')
    # The section's lines stop before the next block's line; the blank lines that end them give way to one newline.
    end = next((block.line - 1 for block in parsed if block.line > section[-1].line), None)
    lines = text.split("\n")[section[0].line - 1 : end]
    while not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n"


def _source(reg, copy, source):
    # What a copy is compared with: the whole document, or its one section; None when that is not exactly one.
    if "section" not in copy:
        return source
    heading = next(section["heading"] for section in reg["section"] if section["id"] == copy["section"])
    found = blocks.sections(source, heading)
    return found[0] if len(found) == 1 else None


def _canon(copy, block):
    # The rules run on the block's text, as their examples did, and never on the kind that canon adds.
    text = block.text
    for rule in copy.get("rule", []):
        text = rule["rx"].sub(rule["replace"], text)
    return blocks.canon(block._replace(text=text))
