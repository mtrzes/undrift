"""The register: validate the dict tomllib gave and compile its patterns (R9-R13, R43). Pure: dicts in, values out."""

import re
import unicodedata

PLACEHOLDER = re.compile(r"(\{id\}|\{value\}|\{date\})")
SLOTS = {
    "{id}": r"\d(?:[\w.-]*\w)?",  # starts on a digit; an id that starts otherwise, such as F3, needs a regex
    # One token holding a word character, plus space-grouped digit triplets ("1 000"); capture trims its edges.
    "{value}": r"\S*\w\S*(?:\s\d{3})*",
}
# Brackets, quotes and sentence punctuation by Unicode category: never the edge of a captured value.
LOOSE = ("Ps", "Pe", "Pi", "Pf", "Po")
ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
DAYS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
TABLES = ("section", "list", "fact", "reference", "copy")
KINDS = ("ordered", "labelled", "keyed")
SHAPES = ("item", "heading", "row", "para")


class ConfigError(Exception):
    pass


# Validates the dict tomllib gave and annotates it in place: every pattern table gains its compiled rx.
def prepare(reg):
    if reg.get("schema_version") != 1:
        raise ConfigError("schema_version must be 1")
    if reg.get("date_order", "dmy") not in ("dmy", "mdy"):
        raise ConfigError('date_order must be "dmy" or "mdy"')
    months = reg.get("months")
    if months is not None and (len(months) != 12 or not all(isinstance(words, list) and words for words in months)):
        raise ConfigError("months must hold 12 lists of month words")
    docs = reg.get("documents", [])
    ids = [*docs, *(_need(entry, "id", f"a [[{name}]] entry") for name in TABLES for entry in reg.get(name, []))]
    for twice in (each for each in ids if ids.count(each) > 1):
        raise ConfigError(f"{twice}: id used twice in the register")
    # The scope record (R50): where each document or copy lives, and what was left out. Only a path is ever read.
    named = [_need(source, "alias", "a [[source]] entry") for source in reg.get("source", [])]
    for source in reg.get("source", []):
        known = source["alias"] in [*docs, *(copy["id"] for copy in reg.get("copy", []))]
        if not known or named.count(source["alias"]) > 1 or ("path" in source) == ("at" in source):
            raise ConfigError(f"{source['alias']}: a source names one document or copy, once, with a path or an at")
    for entry in reg.get("excluded", []):
        _need(entry, "why", _need(entry, "at", "an [[excluded]] entry"))
    sections = {entry["id"]: entry for entry in reg.get("section", [])}
    for section in sections.values():
        _resolve(section, "doc", docs, "document")
        if not isinstance(_need(section, "heading", section["id"]), str):
            raise ConfigError(f"{section['id']}: heading must be a string")
    for lst in reg.get("list", []):
        _check_list(lst, sections, reg)
    for ref in reg.get("reference", []):
        _resolve(ref, "list", [lst["id"] for lst in reg.get("list", [])], "list")
        _pattern(ref, ref["id"], "capture", reg)
    known = names(reg)
    for fact in reg.get("fact", []):
        minimums, retired = fact.get("in", {}), fact.get("retired")
        if not isinstance(minimums, dict) or not all(type(n) is int and n >= 0 for n in minimums.values()):
            raise ConfigError(f"{fact['id']}: in must be a table of document alias and minimum, such as {{ plan = 2 }}")
        if not set(minimums) <= set(docs):
            raise ConfigError(f"{fact['id']}: in names an alias that is not a document")
        for name in (name for name in fact.get("rests_on", []) if name not in known):
            raise ConfigError(f'{fact["id"]}: rests_on lists items (list.id) and facts, and "{name}" names none')
        # Retired wording and a dependent (R54) state no value, so their patterns need no capture.
        bare = retired or ("rests_on" in fact and "value" not in fact)
        value = None if bare else _need(fact, "value", fact["id"])
        for table in _need(fact, "pattern", fact["id"]):
            _pattern(table, fact["id"], "optional" if bare else "capture", reg)
            if not bare and "{date}" in table.get("phrase", ""):
                _iso(value, fact["id"])
    for copy in reg.get("copy", []):
        _resolve(copy, "of", docs, "document")
        if "section" in copy and sections.get(copy["section"], {}).get("doc") != copy["of"]:
            raise ConfigError(f'{copy["id"]}: section "{copy["section"]}" is not a section of "{copy["of"]}"')
        for table in copy.get("rule", []):
            _pattern(table, copy["id"], "rule", reg)
    return reg


def names(reg):
    # What a finding, `where` and `rests_on` call a fact or a registered item: its id, or list.id.
    items = {f"{lst['id']}.{item['id']}" for lst in reg.get("list", []) for item in lst["items"]}
    return items | {fact["id"] for fact in reg.get("fact", [])}


def compile_pattern(table, reg):
    if "regex" in table:
        return re.compile(table["regex"])
    # The split puts each placeholder at an odd index; the literal text around it matches any whitespace run.
    body = "".join(
        f"({SLOTS.get(part) or _date_forms(reg)})" if i % 2 else r"\s+".join(map(re.escape, re.split(r"\s+", part)))
        for i, part in enumerate(PLACEHOLDER.split(table["phrase"]))
    )
    # Lookarounds rather than \b, so a phrase that starts or ends in punctuation still holds on word edges.
    return re.compile(rf"(?<!\w){body}(?!\w)", re.IGNORECASE)


def capture(table, text, reg):
    # The one form both sides of a comparison take: a pattern's capture, and the value it is compared with.
    text, phrase = str(text), table.get("phrase", "")
    if "{date}" in phrase:
        text = norm_date(text, reg)
    elif "{value}" in phrase:
        # A sign such as % or ‰ is punctuation by category too, but its Unicode name ends in SIGN and it stays.
        loose = [ch for ch in text if unicodedata.category(ch) in LOOSE]
        text = text.strip("".join(ch for ch in loose if not unicodedata.name(ch).endswith(" SIGN")))
    return norm_value(text)


def norm_value(value):
    return "".join(str(value).split())


def norm_date(text, reg):
    parts = re.split(r"[./\s-]+", text.strip())
    if len(parts) != 3:
        return text
    if len(parts[0]) == 4:
        year, month, day = parts
    else:
        day, month, year = parts
        if not month.isdigit():
            # The split above drops a month word's dot, so the register's words are compared without theirs.
            names = [[word.casefold().rstrip(".") for word in words] for words in reg.get("months", [])]
            month = next((str(i) for i, words in enumerate(names, 1) if month.casefold() in words), "0")
        elif reg.get("date_order") == "mdy":
            day, month = month, day
        elif reg.get("date_order") != "dmy":
            return text
    if not (year + month + day).isdecimal():
        return text
    y, m, d = int(year), int(month), int(day)
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    # A date that does not exist stays as written, so it mismatches any register date.
    if not 1 <= m <= 12 or not 1 <= d <= DAYS[m - 1] - (m == 2 and not leap):
        return text
    return f"{y:04}-{m:02}-{d:02}"


def _need(table, key, owner):
    if key not in table:
        raise ConfigError(f"{owner}: missing {key}")
    return table[key]


def _resolve(entry, key, ids, kind):
    if _need(entry, key, entry["id"]) not in ids:
        raise ConfigError(f'{entry["id"]}: {key} "{entry[key]}" is not a registered {kind}')


def _iso(value, owner):
    if not ISO_DATE.fullmatch(str(value)):
        raise ConfigError(f'{owner}: value "{value}" is compared with a {{date}} capture, so it must be YYYY-MM-DD')


def _check_list(lst, sections, reg):
    owner = lst["id"]
    _resolve(lst, "section", sections, "section")
    if _need(lst, "kind", owner) not in KINDS:
        raise ConfigError(f"{owner}: kind must be one of {', '.join(KINDS)}")
    if lst["kind"] == "labelled":
        _need(lst, "label", owner)
    if lst["kind"] == "keyed" and _need(lst, "shape", owner) not in SHAPES:
        raise ConfigError(f"{owner}: shape must be one of {', '.join(SHAPES)}")
    marker, local_ids = lst.get("marker", {}), set()
    for item in _need(lst, "items", owner):
        entry = f"{owner}.{_need(item, 'id', owner)}"
        if item["id"] in local_ids:
            raise ConfigError(f"{entry}: id used twice in the list")
        local_ids.add(item["id"])
        # A key phrase is a phrase with no placeholder; compiled here so the checks get it ready.
        item["rx"] = compile_pattern({"phrase": _need(item, "key", entry)}, reg)
        if item["rx"].groups:
            raise ConfigError(f"{entry}: a key phrase holds no placeholder")
        if "status" in item and marker.get("status") != item["status"]:
            raise ConfigError(f'{entry}: status "{item["status"]}" needs a [list.marker] with that status')
        if "value" in item and "{date}" in marker.get("phrase", ""):
            _iso(item["value"], entry)
    # Role: "capture" needs exactly one capture; "optional" allows none (plain markers, like retired wording).
    for key, role in (("label", "capture"), ("marker", "optional")):
        if key in lst:
            _pattern(lst[key], owner, role, reg)
    for item in lst["items"]:
        # A value is checked against the marker's capture, so it needs a status and a marker that captures.
        if "value" in item and not ("status" in item and marker["rx"].groups):
            raise ConfigError(f'{owner}.{item["id"]}: value "{item["value"]}" needs a status and a capturing marker')


def _pattern(table, owner, role, reg):
    try:
        _examples(table, owner, role, reg)
    except re.error as exc:
        raise ConfigError(f"{owner}: {table.get('regex')!r} is not a valid regex or replacement: {exc}") from None


def _examples(table, owner, role, reg):
    if role == "rule":
        _need(table, "regex", owner)
    elif ("phrase" in table) == ("regex" in table):
        raise ConfigError(f"{owner}: a pattern has a phrase or a regex, not both or neither")
    source = table.get("phrase") or table["regex"]
    rx = table["rx"] = compile_pattern(table, reg)
    matches = table.get("match", [])
    if not isinstance(matches, list) or not isinstance(table.get("reject", []), list):
        raise ConfigError(f'{owner}: "{source}" needs match and reject as lists of examples')
    if not matches:
        raise ConfigError(f'{owner}: "{source}" needs a match example')
    if role == "rule":
        # A copy rule is a substitution, not a matcher: R12's reject example guards matchers against matching too much.
        if "reject" in table:
            raise ConfigError(f'{owner}: "{source}" is a copy rule, which takes no reject examples')
        for example in matches:
            gives = rx.sub(_need(table, "replace", owner), _need(example, "text", owner))
            if gives != _need(example, "gives", owner):
                raise ConfigError(f'{owner}: "{source}" turns "{example["text"]}" into "{gives}"')
        return
    if rx.groups > 1 or (role == "capture" and rx.groups != 1):
        wanted = "exactly one" if role == "capture" else "at most one"
        raise ConfigError(f'{owner}: "{source}" captures {rx.groups} values; it needs {wanted}')
    if rx.groups and not any("captures" in example for example in matches):
        raise ConfigError(f'{owner}: "{source}" needs a match example with the value it captures')
    if "regex" in table and not table.get("reject"):
        raise ConfigError(f'{owner}: "{source}" is a regex, so it needs a reject example')
    for example in matches:
        found = rx.search(_need(example, "text", owner))
        if not found:
            raise ConfigError(f'{owner}: "{source}" does not match "{example["text"]}"')
        got = found[rx.groups]  # the capture, or the whole match of a pattern that captures nothing
        if "captures" in example and capture(table, got, reg) != capture(table, example["captures"], reg):
            raise ConfigError(f'{owner}: "{source}" captures "{got}" in "{example["text"]}"')
    for text in table.get("reject", []):
        if rx.search(text):
            raise ConfigError(f'{owner}: "{source}" matches the reject example "{text}"')


def _date_forms(reg):
    forms = [ISO_DATE.pattern]
    if reg.get("date_order"):
        forms.append(r"\d{1,2}[./-]\d{1,2}[./-]\d{4}")
    if reg.get("months"):
        words = "|".join(re.escape(word.rstrip(".")) for month in reg["months"] for word in month)
        forms.append(rf"\d{{1,2}}\.?\s+(?:{words})\.?\s+\d{{4}}")
    return "|".join(forms)
