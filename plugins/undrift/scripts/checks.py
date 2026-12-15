"""The checks and the lookup: a prepared register and parsed documents in, findings out (R15-R24, R51). Pure."""

import difflib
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
        *check_copies(reg, docs),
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
                if "value" in fact  # a dependent states no value, so only its minimums are checked
                and register.capture(match.pattern, match.captured, reg)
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
        home = home_items(reg, docs, lst)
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
            own = [item for item in used if item.id == local_id(lst, entry["id"], reg)]
            # A keyed item is found by its key phrase, so it cannot move: it is there, missing, or there twice.
            holders = own if keyed else [item for item in used if entry["rx"].search(item.body)]
            for extra in holders[1:]:
                note = f"{key} is also in the item at line {doc[holders[0].index].line}"
                raised.append(("key-ambiguous", entry["id"], extra, note))
            now = ", ".join(item.id for item in holders)
            where = f"{key} is now in item {now}" if holders else f"{key} is in no item"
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
        registered = {local_id(lst, entry["id"], reg) for entry in lst["items"]}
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
            home = home_items(reg, docs, lst)
            if not home:
                continue
            targets = landed(reg, lst, {item.id for item in home[1]}, hit)
            # Overlapping spans are one citation, so patterns bound to two lists cannot both be right about it.
            over = [each for each in hits if each.index == hit.index and each.start < hit.end and hit.start < each.end]
            rivals = sorted({each.pattern["list"] for each in over} - {lst["id"]})
            if rivals:
                code, note = "ref-ambiguous", f"patterns bound to other lists match it too: {', '.join(rivals)}"
            elif not targets:
                code, note = "ref-broken", f'lands on no item of "{lst["id"]}"'
            elif len(targets) > 1:
                if lst["kind"] == "keyed":  # a keyed item is named by its register id, as written
                    targets = [str(e["id"]) for e in lst["items"] if local_id(lst, e["id"], reg) in targets]
                code, note = "ref-ambiguous", f'lands on {len(targets)} items of "{lst["id"]}": {", ".join(targets)}'
            else:
                continue
            captured = f', captured "{hit.captured or ""}", {note}'
            found.append(_error(code, ref, alias, docs[alias][hit.index], hit, captured))
    return found


def landed(reg, lst, ids, hit):
    # The local ids, among those given, that a citation of the list lands on.
    captured = hit.captured or ""  # a group that took no part captures nothing: the empty id, which lands on no item
    if lst["kind"] == "keyed":
        held = [local_id(lst, entry["id"], reg) for entry in lst["items"] if entry["rx"].search(captured)]
        return [local for local in held if local in ids]
    cited = register.capture(hit.pattern, captured, reg)
    return sorted(local for local in ids if register.capture(hit.pattern, local, reg) == cited)


def where(reg, docs, target):
    # What the register ties to a target, before an edit (R51): each entry as (kind, id, note, places), a place as
    # (alias, line, text). A fact's places are its occurrences; an item's are the item and the citations landing on it.
    for finding in check_sections(reg, docs):  # its items and the copies of it cannot be found: say so, list nothing
        raise register.ConfigError(f'section "{finding.entry}": {finding.note}, so the lookup would miss what it holds')
    aliases, facts, lists = reg.get("documents", []), reg.get("fact", []), reg.get("list", [])
    stated = {(fact["id"], alias): occurrences(fact["pattern"], docs[alias]) for fact in facts for alias in aliases}
    cites = [(alias, hit) for alias in aliases for hit in _matches(reg.get("reference", []), docs[alias])]
    held = []  # each item a document holds under an id: its name as a finding gives it, its list, home, item, entry
    for lst in lists:
        home, items = home_items(reg, docs, lst)
        entries = {local_id(lst, entry["id"], reg): entry for entry in lst["items"]}
        for item in (item for item in items if item.id is not None):  # a keyed block with no key phrase has no id
            entry = entries.get(item.id)
            held.append((f"{lst['id']}.{entry['id'] if entry else item.id}", lst, home, item, entry))

    def lands(lst, item, hit):
        return hit.pattern["list"] == lst["id"] and item.id in landed(reg, lst, {item.id}, hit)

    def place(alias, index, text):
        # A whole-document copy holds every block of its source; a section copy holds the blocks of its section.
        block, copies = docs[alias][index], [copy for copy in reg.get("copy", []) if copy["of"] == alias]
        holds = [c["id"] for c in copies if "section" not in c or block in section_of(reg, c["section"], docs[alias])]
        return alias, block.line, text + (f", in copy {', '.join(holds)}" if holds else "")

    alias, _, line = target.rpartition(":")
    wanted = {target}
    if alias in aliases and line.isdecimal():
        # A place is the block that holds the line: the facts stated in it, the items it belongs to or cites.
        at = max((i for i, block in enumerate(docs[alias]) if block.line <= int(line)), default=-1)
        wanted = {fact for (fact, doc), hits in stated.items() if doc == alias and any(hit.index == at for hit in hits)}
        wanted |= {
            name
            for name, lst, home, item, _ in held
            if (home == alias and item.index <= at < blocks.extent(docs[alias], item.index))
            or any(lands(lst, item, hit) for doc, hit in cites if doc == alias and hit.index == at)
        }
    elif target not in register.names(reg):
        raise register.ConfigError(f'"{target}" names no fact, no item (list.id) and no place (alias:line)')
    wanted |= {fact["id"] for fact in facts if wanted & set(fact.get("rests_on", []))}  # direct dependents (R55)
    found = []
    for fact in (fact for fact in facts if fact["id"] in wanted):
        minimum = ", ".join(f"{doc} {n}" for doc, n in fact.get("in", {}).items())
        said = [f'value "{fact["value"]}"'] if "value" in fact else []
        said += [f"rests on {', '.join(fact['rests_on'])}"] if "rests_on" in fact else []
        note = "retired" if fact.get("retired") else ", ".join([*said, f"minimum {minimum or 'none'}"])
        hits = [(alias, hit) for alias in aliases for hit in stated[fact["id"], alias]]
        found.append(
            ("fact", fact["id"], note, [place(alias, hit.index, f'matched "{hit.matched}"') for alias, hit in hits])
        )
    for name, lst, home, item, entry in (each for each in held if each[0] in wanted):
        note = f'key "{entry["key"]}"' if entry else "no register entry"
        cited = [
            place(doc, hit.index, f'cited: matched "{hit.matched}"') for doc, hit in cites if lands(lst, item, hit)
        ]
        found.append(("item", name, note, [place(home, item.index, "the item"), *cited]))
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


def home_items(reg, docs, lst):
    # A list's home document and its items as the checks compare them: index into the document, id through local_id.
    # None when the list's section did not resolve, which check_sections reports once.
    alias = next(entry["doc"] for entry in reg["section"] if entry["id"] == lst["section"])
    section = section_of(reg, lst["section"], docs[alias])
    if section is None:
        return None
    start = docs[alias].index(section[0])
    return alias, [
        item._replace(id=None if item.id is None else local_id(lst, item.id, reg), index=start + item.index)
        for item in items_in(lst, section)
    ]


def section_of(reg, section_id, doc):
    # The one run of blocks a registered section names in a parsed document; None when that is not exactly one.
    heading = next(section["heading"] for section in reg["section"] if section["id"] == section_id)
    found = blocks.sections(doc, heading)
    return found[0] if len(found) == 1 else None


def local_id(lst, value, reg):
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


def _error(code, entry, alias, block, match, value):
    return Finding(code, "error", entry["id"], alias, block.line, block.text, f'matched "{match.matched}"{value}')


def check_copies(reg, docs):
    found = []
    for copy in reg.get("copy", []):
        source, held = docs[copy["of"]], docs[copy["id"]]
        if "section" in copy:
            source = section_of(reg, copy["section"], source)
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
    section = section_of(reg, copy["section"], parsed)
    if section is None:
        raise register.ConfigError(f'{copy_id}: "{copy["of"]}" does not hold exactly one section "{copy["section"]}"')
    # The section's lines stop before the next block's line; the blank lines that end them give way to one newline.
    end = next((block.line - 1 for block in parsed if block.line > section[-1].line), None)
    lines = text.split("\n")[section[0].line - 1 : end]
    while not lines[-1].strip():
        lines.pop()
    return "\n".join(lines) + "\n"


def _canon(copy, block):
    # The rules run on the block's text, as their examples did, and never on the kind that canon adds.
    text = block.text
    for rule in copy.get("rule", []):
        text = rule["rx"].sub(rule["replace"], text)
    return blocks.canon(block._replace(text=text))
