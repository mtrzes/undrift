"""The checks: a prepared register and parsed documents in, findings out (R18, R21). Pure: values in, values out."""

from collections import namedtuple

import register

Finding = namedtuple("Finding", "code severity entry doc line text note")
Match = namedtuple("Match", "index start end matched captured pattern")

SEVERITIES = ("error", "warning", "config")


def check(reg, docs):
    found = check_facts(reg, docs)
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
