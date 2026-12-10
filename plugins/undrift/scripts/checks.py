"""The checks: a prepared register and parsed documents in, findings out (R18, R21). Pure: values in, values out."""

from collections import namedtuple

import blocks
import register

Finding = namedtuple("Finding", "code severity entry doc line text note")
Match = namedtuple("Match", "index start end matched captured pattern")
Item = namedtuple("Item", "id index body")

SEVERITIES = ("error", "warning", "config")


def check(reg, docs):
    found = [
        *check_sections(reg, docs),
        *check_ids(reg, docs),
        *check_refs(reg, docs),
        *check_facts(reg, docs),
    ]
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


def check_sections(reg, docs):
    found = []
    for section in reg.get("section", []):
        hits = blocks.sections(docs[section["doc"]], section["heading"])
        code, note = "section-missing", f'no heading "{section["heading"]}"'
        if hits:
            lines = ", ".join(str(hit[0].line) for hit in hits)
            code, note = "section-ambiguous", f'{len(hits)} headings "{section["heading"]}" (lines {lines})'
        if len(hits) != 1:
            found.append(Finding(code, "config", section["id"], section["doc"], None, None, note))
    return found


def check_ids(reg, docs):
    found = []
    for lst in reg.get("list", []):
        home = _items(reg, docs, lst)
        if not home:
            continue
        alias, items = home
        doc, keyed, marker, used, raised = docs[alias], lst["kind"] == "keyed", lst.get("marker"), [], []
        for item in items:
            first = next((each for each in used if each.id == item.id), None)
            if first and not keyed:
                note = f'local id "{item.id}" is already held by the item at line {doc[first.index].line}'
                raised.append(("item-duplicate", item.id, item, note))
            else:
                used.append(item)  # the first block with a local id is the item every other check reads
        for entry in lst["items"]:
            key = f'key phrase "{entry["key"]}"'
            own = [item for item in used if item.id == _local(lst, entry["id"], reg)]
            # A keyed item is found by its key phrase, so it cannot move: it is there, missing, or there twice.
            holders = own if keyed else [item for item in used if entry["rx"].search(item.body)]
            for extra in holders[1:]:
                note = f"{key} is also in the item at line {doc[holders[0].index].line}"
                raised.append(("key-ambiguous", entry["id"], extra, note))
            now = ", ".join(item.id for item in holders)
            where = f"{key} is now in item {now}" if now else f"{key} is in no item"
            if not own:
                raised.append(("item-missing", entry["id"], None, f'no item "{entry["id"]}": {where}'))
            elif own[0] not in holders:
                raised.append(("item-moved", entry["id"], own[0], where))
            elif marker:
                # Read only on an item that holds its key phrase: a moved item's marker belongs to another entry.
                hit = marker["rx"].search(own[0].body)
                status = f'register status "{entry["status"]}"' if "status" in entry else "no register status"
                if bool(hit) != ("status" in entry):
                    note = f'matched "{hit[0]}", {status}' if hit else f"no marker, {status}"
                    raised.append(("item-status", entry["id"], own[0], note))
                elif hit and "value" in entry:
                    value = hit[marker["rx"].groups]
                    if register.capture(marker, value, reg) != register.capture(marker, entry["value"], reg):
                        note = f'matched "{hit[0]}", captured "{value}", register value "{entry["value"]}"'
                        raised.append(("item-value", entry["id"], own[0], note))
        registered = {_local(lst, entry["id"], reg) for entry in lst["items"]}
        for item in used:
            if item.id not in registered:
                note = "holds no registered key phrase" if keyed else f'no register entry for item "{item.id}"'
                raised.append(("item-unregistered", item.id, item, note))
        for code, local, item, note in raised:
            block = doc[item.index] if item else None
            entry = lst["id"] if local is None else f"{lst['id']}.{local}"
            severity = "config" if code == "key-ambiguous" else "error"
            found.append(Finding(code, severity, entry, alias, block and block.line, block and block.text, note))
    return found


def check_refs(reg, docs):
    found = []
    for alias in reg.get("documents", []):  # citations are read in documents only, never in a copy
        hits = _matches(reg.get("reference", []), docs[alias])
        for hit in hits:
            ref = hit.pattern
            lst = next(lst for lst in reg["list"] if lst["id"] == ref["list"])
            home = _items(reg, docs, lst)
            if not home:
                continue
            # A group that took no part captures nothing: read as the empty id, which lands on no item.
            ids, captured = {item.id for item in home[1]}, hit.captured or ""
            if lst["kind"] == "keyed":
                held = [entry for entry in lst["items"] if entry["rx"].search(captured)]
                targets = [str(entry["id"]) for entry in held if _local(lst, entry["id"], reg) in ids]
            else:
                cited = register.capture(ref, captured, reg)
                targets = sorted(local for local in ids if register.capture(ref, local, reg) == cited)
            # Overlapping spans are one citation, so patterns bound to two lists cannot both be right about it.
            over = [each for each in hits if each.index == hit.index and each.start < hit.end and hit.start < each.end]
            rivals = sorted({each.pattern["list"] for each in over} - {lst["id"]})
            if rivals:
                code, note = "ref-ambiguous", f"patterns bound to other lists match it too: {', '.join(rivals)}"
            elif not targets:
                code, note = "ref-broken", f'lands on no item of "{lst["id"]}"'
            elif len(targets) > 1:
                code, note = "ref-ambiguous", f'lands on {len(targets)} items of "{lst["id"]}": {", ".join(targets)}'
            else:
                continue
            found.append(_error(code, ref, alias, docs[alias][hit.index], hit, f', captured "{captured}", {note}'))
    return found


def items_in(lst, section):
    kind, found = lst["kind"], []
    # The section's own heading is never an item, so a keyed list of headings reads the ones below it.
    level = min((block.level for block in section[1:] if block.kind == lst.get("shape")), default=None)
    for index, block in enumerate(section[1:], 1):
        body = "\n".join(each.plain for each in section[index : blocks.extent(section, index)])
        header = block.kind == "row" and section[index - 1].kind != "row"  # a table's first row, never a keyed item
        if kind == "ordered":
            ids = [block.n] if block.kind == "item" and block.level == 1 and block.n is not None else []
        elif kind == "labelled":
            label = lst["label"]["rx"].search(block.plain)
            ids = [label[1] or ""] if label else []  # a group that took no part is the empty id
        elif block.kind == lst["shape"] and block.level == level and not header:
            # One item per registered key phrase the block holds; a block that holds none has no local id.
            ids = [entry["id"] for entry in lst["items"] if entry["rx"].search(body)] or [None]
        else:
            ids = []
        found += [Item(local, index, body) for local in ids]
    return found


def _items(reg, docs, lst):
    # A list's home document and its items as the checks compare them: index into the document, id through _local.
    # None when the list's section did not resolve, which check_sections reports once.
    section = next(entry for entry in reg["section"] if entry["id"] == lst["section"])
    doc = docs[section["doc"]]
    hits = blocks.sections(doc, section["heading"])
    if len(hits) != 1:
        return None
    start = doc.index(hits[0][0])
    return section["doc"], [
        item._replace(id=None if item.id is None else _local(lst, item.id, reg), index=start + item.index)
        for item in items_in(lst, hits[0])
    ]


def _local(lst, value, reg):
    # The form local ids are compared in: a label's capture as its pattern normalizes it, any other id as a string.
    return register.capture(lst.get("label", {}), value, reg)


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
