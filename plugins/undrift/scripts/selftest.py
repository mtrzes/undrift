"""The mutation selftest (R36): the check run again on documents with a drift planted for each register entry. Pure."""

import re
from collections import namedtuple

import blocks
import checks
import register

Plant = namedtuple("Plant", "entry outcome note")

LAST_DIGIT = re.compile(r"\d(?=\D*\Z)")
MARKER = "undrift"  # the word a copy plant appends, and the id no keyed item holds
NO_SECTION = "the section did not resolve"


def selftest(reg, docs):
    base, plants = set(checks.check(reg, docs)), []
    items = [(lst, item) for lst in reg.get("list", []) for item in lst["items"]]
    planted = [(f"{lst['id']}.{item['id']}", plant_item(reg, docs, lst, item)) for lst, item in items]
    for table, plant in (("fact", plant_fact), ("reference", plant_ref), ("copy", plant_copy)):
        planted += [(each["id"], plant(reg, docs, each)) for each in reg.get(table, [])]
    for entry, runs in planted:
        if isinstance(runs, str):  # the reason no mutation applies
            plants.append(Plant(entry, "skipped", runs))
            continue
        codes, lost = set(), []
        for mutated, wanted in runs:
            # Only what the plant added counts, and only an error: a warning never fails a check, so it catches nothing.
            found = set(checks.check(reg, mutated)) - base
            new = [finding for finding in found if finding.entry == entry and finding.severity == "error"]
            codes |= {finding.code for finding in new}
            # Each wanted line needs a new error of its own; None stands for a new error at any line.
            lost += [label for line, label in wanted.items() if not any(line in (None, each.line) for each in new)]
        note = f"no new error for {lost[0]}" if lost else ", ".join(sorted(codes))
        plants.append(Plant(entry, "missed" if lost else "caught", note))
    return plants


# Each mutator returns its runs, or the reason no mutation applies. A run is the documents with a drift planted, as new
# lists, and what must come of it: {line: label}, a new error naming the entry at each line, None for any line.
def plant_item(reg, docs, lst, item):
    home = checks.home_items(reg, docs, lst)
    if not home:
        return NO_SECTION
    alias, found = home
    index = next((each.index for each in found if each.id == checks.local_id(lst, item["id"], reg)), None)
    if index is None:
        return "the document holds no such item"
    # The whole item goes, head and extent: a child block left behind would join the item before it.
    doc = docs[alias]
    return [({**docs, alias: doc[:index] + doc[blocks.extent(doc, index) :]}, {None: "this item"})]


def plant_fact(reg, docs, fact):
    if "value" not in fact and not fact.get("retired"):
        return "it states no value"  # a dependent (R54): no capture to change, and its wording is not retired
    aliases, runs, reason = reg.get("documents", []), [], "no occurrence in any document"
    for table in fact["pattern"]:  # one run per pattern, so a blind pattern cannot hide behind a live one
        wanted = {None: f'pattern "{table.get("phrase") or table["regex"]}"'}
        if fact.get("retired") and aliases:
            # Retired wording has no occurrence to change, so the pattern's first match example comes back.
            back = blocks.parse(table["match"][0]["text"])
            runs.append(({**docs, aliases[0]: docs[aliases[0]] + back}, wanted))
        elif first := _first(table, reg, docs):
            # The last digit goes up by one, 9 to 0 so the value keeps its length; a value with no digit is reversed.
            bumped, digits = LAST_DIGIT.subn(lambda digit: str((int(digit[0]) + 1) % 10), first[2][1])
            new = bumped if digits else first[2][1][::-1]
            if register.capture(table, new, reg) == register.capture(table, first[2][1], reg):
                reason = "its value has no digit and reads the same reversed"
            else:
                runs.append((_swap(docs, *first, new), wanted))
    return runs or reason


def plant_ref(reg, docs, ref):
    lst = next(lst for lst in reg["list"] if lst["id"] == ref["list"])
    home, first = checks.home_items(reg, docs, lst), _first(ref, reg, docs)
    if not home or not first:
        return "matches no citation in any document" if home else NO_SECTION
    new = MARKER
    if lst["kind"] != "keyed":
        # The cited id with 0 appended until no item holds it, compared as check_refs compares a citation.
        taken, new = {register.capture(ref, item.id, reg) for item in home[1]}, first[2][1] + "0"
        while register.capture(ref, new, reg) in taken:
            new += "0"
    return [(_swap(docs, *first, new), {None: "this reference"})]


def plant_copy(reg, docs, copy):
    if "section" in copy and checks.section_of(reg, copy["section"], docs[copy["of"]]) is None:
        return NO_SECTION
    # A block the check already reports proves nothing, so the marker goes on every other block, in one run.
    # check_copies gives only copy-stale findings, and a source-side one has no line, so it names no block.
    stale = {finding.line for finding in checks.check_copies(reg, docs) if finding.entry == copy["id"]}
    held = [each if each.line in stale else each._replace(text=f"{each.text} {MARKER}") for each in docs[copy["id"]]]
    wanted = {block.line: f"line {block.line}" for block in docs[copy["id"]] if block.line not in stale}
    return [({**docs, copy["id"]: held}, wanted)] if wanted else "the copy holds no block that is not already stale"


def _first(table, reg, docs):
    # A pattern's first match that captured a value, in document order: (alias, block index, match), or None.
    for alias in reg.get("documents", []):
        for index, block in enumerate(docs[alias]):
            hit = next((hit for hit in table["rx"].finditer(block.plain) if hit[1] is not None), None)
            if hit:
                return alias, index, hit
    return None


def _swap(docs, alias, index, match, new):
    # The documents with one capture rewritten in its block's plain, which is all the fact and reference checks read.
    doc, (start, end) = list(docs[alias]), match.span(1)
    doc[index] = doc[index]._replace(plain=doc[index].plain[:start] + new + doc[index].plain[end:])
    return {**docs, alias: doc}
