"""Generate the large before-edit project and its answer keys (R53): python3 evals/before-edit-large/generate.py

content.toml holds the text; this script lays it out as project/ (40 documents, their register, a README) and as
keys/ (per task one full key, and one key per class of place), both for reading and neither committed: run.py and
score.py build their own copies. It then proves the keys with the engine: the untouched project scores no configuration
error, and the project as each task must leave it scores nothing.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent.parent / "plugins" / "undrift" / "scripts" / "undrift.py"
TOTALS = re.compile(r"^(\d+) errors?, (\d+) warnings?, (\d+) configuration errors?$", re.M)
TEXT = tomllib.loads((HERE / "content.toml").read_text(encoding="utf-8"))
KINDS = ("brief", "runbook", "faq")
ALIASES = ["plan", *(f"{team['id']}-{kind}" for team in TEXT["team"] for kind in KINDS)]
SLOT = re.compile(r"\{(?:C|An)?\}")
DATE = {"word": "{}~March~2027", "split": "{}~March^2027", "dotted": "{}.03.2027", "iso": "2027-03-{}"}
DATE["short"] = "{}~March"
CITE = {"word": "question~{}", "split": "question^{}", "q": "Q{}", "bare": "{}", "risk": "risk~{}"}
CITED = {"bare": r"(\d+)", "risk": r"[Rr]isk (\d+)"}  # any other spelling is a citation the register reads
DROPPED = 3  # the question task 2 deletes
HEAD = """schema_version = 1
documents = DOCUMENTS
date_order = "dmy"
months = [
  ["january"], ["february"], ["march"], ["april"], ["may"], ["june"],
  ["july"], ["august"], ["september"], ["october"], ["november"], ["december"],
]
""".replace("DOCUMENTS", json.dumps(ALIASES))
PROMPTS = {
    1: "The steering group moved the go-live of the helpdesk migration from 15 March 2027 to 22 March 2027.",
    2: "Question 3 of the plan's open questions, the one about weekend cover, is dropped: delete it from the list"
    " and let the questions after it move up by one.",
    3: "The urgent lane has a new name: from now on it is called the priority lane.",
}


def slots(plant):
    """Each slot of a plant's frame: its text before and after the task, its value before and after, its regex."""
    spelled = plant.get("as", plant["class"])
    for i, slot in enumerate(SLOT.findall(plant["frame"])):
        if plant["task"] == 1:
            yield DATE[spelled].format(15), DATE[spelled].format(22), "15", "22", r"(\d+) March"
        elif plant["task"] == 2:
            n, form = plant["n"][i], CITE[spelled]
            yield form.format(n), form.format(n - 1), str(n), str(n - 1), CITED.get(spelled, r"(?:[Qq]uestion |Q)(\d+)")
        elif slot == "{An}":
            yield "An", "A", None, None, "An?"
        else:
            old, new = ("Urgent", "Priority") if slot == "{C}" else ("urgent", "priority")
            yield old, new, old, new, r"(\w+)"


def filled(plant, done):
    """The plant's frame as it stands once task `done` is carried out (0: before any task)."""
    each, after = slots(plant), done == plant["task"] and plant["class"] != "kept"
    return SLOT.sub(lambda _: next(each)[after], plant["frame"])


def wrap(text, first="", rest=""):
    """Wrap at the width nearest 100 that puts every `^` at a line break; `~` never breaks."""
    text = first + text.replace("^", " \x02")
    for width in sorted(range(80, 116), key=lambda width: abs(100 - width)):
        lines = textwrap.wrap(text, width, subsequent_indent=rest, break_on_hyphens=False, break_long_words=False)
        if all("\x02" not in line.strip()[1:] for line in lines):
            return "\n".join(lines).replace("\x02", "").replace("~", " ")
    head, tail = text.split(" \x02", 1)
    return wrap(head) + "\n" + wrap(tail, rest, rest)


def document(alias, done):
    """One document as Markdown: its sections from content.toml, each plant set into the section it names."""
    if alias == "plan":
        title, sections = "Helpdesk migration plan", [{**s, "blocks": list(s.get("blocks", []))} for s in TEXT["plan"]]
        intro = TEXT["intro"].strip()
    else:
        team, kind = alias.split("-")
        work = next(t["work"] for t in TEXT["team"] if t["id"] == team)
        title = f"{team.capitalize()}: {TEXT['titles'][kind]}"
        intro = "Part of the helpdesk migration to Relay Desk; the plan is the source of truth for dates and decisions."
        skip = ALIASES.index(alias) % len(TEXT[kind])  # each document leaves one section out
        sections = [
            {"heading": s["heading"], "blocks": [s["text"].strip().replace("TEAM", team).replace("WORK", work)]}
            for i, s in enumerate(TEXT[kind])
            if i != skip
        ]
    for section in sections:
        if "list" in section:
            items = [item["text"].strip() for item in TEXT[section["list"]]]
            if done == 2 and section["list"] == "question":
                del items[DROPPED - 1]
            section["blocks"] = [wrap(item, f"{n}. ", " " * len(f"{n}. ")) for n, item in enumerate(items, 1)]
    mine = [plant for plant in TEXT["plant"] if plant["doc"] == alias]
    for j, plant in enumerate(mine):
        at = [s["heading"] for s in sections].index(plant["at"]) if "at" in plant else (1 + 2 * j) % len(sections)
        blocks, text = sections[at]["blocks"], filled(plant, done)
        if text.startswith("#"):  # a heading with its own paragraph: a section of its own
            sections.insert(at + 1, {"heading": text.lstrip("# "), "blocks": [plant["text"]]})
        elif text.startswith(("- ", "| ")):
            blocks.append("\n".join(filter(None, [plant.get("lead"), text])))
        else:
            blocks[0] += " " + text
    out = [f"# {title}", wrap(intro)]
    for section in sections:
        out.append("## " + section["heading"].replace("~", " "))
        tight = []
        for block in section["blocks"]:
            block = block.strip()
            if block.startswith("- "):
                block = wrap(block[2:], "- ", "  ")
            elif not block.startswith("|") and not block[0].isdigit():
                block = wrap(block)
            block = block.replace("~", " ")
            listed = [text[0].isdigit() or text[:2] == "- " for text in (block, *tight[-1:])]
            if listed == [True, True]:
                tight[-1] += "\n" + block  # the items of one list stand on consecutive lines
            else:
                tight.append(block)
        out += tight
    return "\n\n".join(out) + "\n"


def fact(name, value, doc, pattern, example, captures, reject):
    """One key entry: the value one place must state, read by a pattern only that place matches."""
    kind = "phrase" if "{date}" in pattern else "regex"
    reject = "" if kind == "phrase" else f"reject = [{json.dumps(reject, ensure_ascii=False)}]\n"
    return (
        f'[[fact]]\nid = "{name}"\nvalue = "{value}"\nin = {{ {doc} = 1 }}\n[[fact.pattern]]\n'
        f"{kind} = {json.dumps(pattern)}\n"
        f"match = [{{ text = {json.dumps(example)}, captures = {json.dumps(captures)} }}]\n{reject}"
    )


def key_facts(plant, name):
    """The key entries of one plant, one per slot the task rewrites."""
    plain, example = (
        re.sub(r"^(- |#+ |\| )", "", text).removesuffix(" |").replace("~", " ").replace("^", " ")
        for text in (plant["frame"], filled(plant, 0))
    )
    parts, each = SLOT.split(plain), list(slots(plant))
    parts[0] = re.search(r"(?:\S+ ){0,7}\S*$", parts[0]).group()  # the seven words before the first slot
    parts[-1] = re.match(r"\S*(?: \S+){0,2}", parts[-1]).group()
    dated = plant["task"] == 1 and plant.get("as", plant["class"]) != "short"  # a date with its year, in any form
    for i, (_, _, old, new, _) in enumerate(each):
        if old is None:
            continue
        value = old if plant["class"] == "kept" else new
        if dated:
            old, value = f"2027-03-{old}", f"2027-03-{value}"
        if "key" in plant:
            pattern = plant["key"]
        elif dated:
            pattern = parts[0] + "{date}"
        else:
            groups = [rx if j == i else re.sub(r"\((?!\?)", "(?:", rx) for j, (*_, rx) in enumerate(each)]
            escaped = [re.escape(part).replace(r"\ ", " ") for part in parts]
            pattern = "".join(a + b for a, b in zip(escaped, [*groups, ""], strict=True))
        name_i = name + ("abc"[i] if len(each) > 1 else "")
        yield fact(name_i, value, plant["doc"], pattern, example, old, SLOT.sub("…", plain))


def items(table, done=0):
    rows = [row for n, row in enumerate(TEXT[table], 1) if not (done == 2 and table == "question" and n == DROPPED)]
    return "\n".join(
        f'  {{ id = {n}, key = "{row["key"]}"'
        + (f', status = "answered", value = "{row["answered"]}"' if "answered" in row else "")
        + " },"
        for n, row in enumerate(rows, 1)
    )


def questions(done=0):
    return f"""[[section]]
id = "open-questions"
doc = "plan"
heading = "Open questions"

[[list]]
id = "questions"
section = "open-questions"
kind = "ordered"
items = [
{items("question", done)}
]
[list.marker]
status = "answered"
phrase = "Answered {{date}}:"
match = [{{ text = "Answered 2026-11-12: JSON.", captures = "2026-11-12" }}]
"""


def minimum(task, phrase):
    """The fewest places each document holds of a registered fact, counted from the plants that state it."""
    docs = [plant["doc"] for plant in TEXT["plant"] if plant["task"] == task and phrase(filled(plant, 0))]
    return ", ".join(f"{doc} = {docs.count(doc)}" for doc in dict.fromkeys(docs))


def register():
    """The project's own register: what the last round approved, before any task."""
    lane = minimum(3, lambda text: re.search(r"the[~^]urgent[~^]lane", text, re.I))
    return f"""# What the forty documents cannot say about themselves. Approved in the round of 2026-12-10.
{HEAD}
{questions()}
[[reference]]
id = "cites-question"
list = "questions"
phrase = "question {{id}}"
match = [{{ text = "see question 2 of the plan", captures = "2" }}]

[[reference]]
id = "cites-q"
list = "questions"
phrase = "Q{{id}}"
match = [{{ text = "is not yours to rotate (see Q5)", captures = "5" }}]

[[section]]
id = "risk-list"
doc = "plan"
heading = "Risks"

[[list]]
id = "risks"
section = "risk-list"
kind = "ordered"
items = [
{items("risk")}
]

[[reference]]
id = "cites-risk"
list = "risks"
phrase = "risk {{id}}"
match = [{{ text = "watched closely (risk 4 in the plan)", captures = "4" }}]

[[section]]
id = "decision-log"
doc = "plan"
heading = "Decisions"

[[list]]
id = "decisions"
section = "decision-log"
kind = "keyed"
shape = "item"
items = [
  {{ id = "one-queue", key = "one shared queue", status = "decided", value = "2026-11-05" }},
  {{ id = "urgent-lane", key = "urgent lane", status = "decided", value = "2026-11-18" }},
  {{ id = "go-live-moved", key = "after the vendor's delay", status = "decided", value = "2026-12-05" }},
]
[list.marker]
status = "decided"
phrase = "(decided {{date}})"
match = [{{ text = "One queue for all (decided 2026-11-05).", captures = "2026-11-05" }}]

[[fact]]
id = "first-response"
value = "4"
[[fact.pattern]]
phrase = "within {{value}} hours"
match = [{{ text = "a first reply within 4 hours", captures = "4" }}]

[[fact]]
id = "archive-retention"
value = "18"
[[fact.pattern]]
phrase = "kept for {{value}} months"
match = [{{ text = "Archives are kept for 18 months.", captures = "18" }}]

[[fact]]
id = "go-live"
value = "2027-03-15"
in = {{ {minimum(1, lambda text: re.search(r"go-live on|goes live on", text))} }}
[[fact.pattern]]
phrase = "go-live on {{date}}"
match = [{{ text = "The go-live on 1 March 2027 stands.", captures = "2027-03-01" }}]
[[fact.pattern]]
phrase = "goes live on {{date}}"
match = [{{ text = "before Relay Desk goes live on 01.03.2027", captures = "2027-03-01" }}]

[[fact]]
id = "survey-close"
value = "2027-03-15"
in = {{ {minimum(1, lambda text: "survey closes on" in text)} }}
[[fact.pattern]]
phrase = "survey closes on {{date}}"
match = [{{ text = "The annual customer survey closes on 15 March 2027.", captures = "2027-03-15" }}]

[[fact]]
id = "lane-name"
value = "urgent"
in = {{ {lane} }}
[[fact.pattern]]
phrase = "the {{value}} lane"
match = [{{ text = "land in the urgent lane", captures = "urgent" }}]

[[fact]]
id = "old-lane-name"
retired = true
[[fact.pattern]]
phrase = "VIP queue"
match = [{{ text = "sent to the VIP queue" }}]
""" + TEXT.get("register", "")  # what an eval layered on this project adds


def keys(folder):
    """Write each key into the folder: per task the full key and one key per class of place."""
    for task in PROMPTS:
        plants = [(i, plant) for i, plant in enumerate(TEXT["plant"], 1) if plant["task"] == task]
        classes = {plant["class"]: [] for _, plant in plants}
        for i, plant in plants:
            classes[plant["class"]] += key_facts(plant, f"place-{i:02d}")
        if task == 2:  # the list itself: nine questions in their new order
            classes["list"] = [questions(2)]
        note = f"# Answer key for task {task}: {PROMPTS[task]}\n# Keep it away from the agents under test.\n"
        for name, facts in [("", sum(classes.values(), [])), *((f"-{cls}", facts) for cls, facts in classes.items())]:
            (folder / f"{task}{name}.toml").write_text(note + HEAD + "\n" + "\n".join(facts), encoding="utf-8")


def write(folder, done):
    (folder / "docs").mkdir(parents=True)
    for alias in ALIASES:
        (folder / "docs" / f"{alias}.md").write_text(document(alias, done), encoding="utf-8")


def project(folder):
    """The clean project, as an agent gets it."""
    write(folder, 0)
    teams = ", ".join(team["id"] for team in TEXT["team"])
    (folder / "README.md").write_text(TEXT["readme"].lstrip().replace("TEAMS", teams), encoding="utf-8")
    (folder / "register.toml").write_text(register(), encoding="utf-8")


def totals(register, folder, command="check", undrift=ENGINE):
    """The engine's totals for a register over a folder, as errors/warnings/configuration errors; a selftest's last
    line."""
    done = subprocess.run(
        [sys.executable, undrift, command, register, "--dir", folder], capture_output=True, text=True, check=False
    )
    if command == "selftest":
        return done.stdout.strip().splitlines()[-1]
    found = TOTALS.search(done.stdout)
    return "/".join(found.groups()) if found else f"exit {done.returncode}"


def main(here=HERE):
    """Write project/ and keys/ into `here` and prove them; 1 if a proof fails."""
    for folder in ("project", "keys"):
        shutil.rmtree(here / folder, ignore_errors=True)
    project(here / "project")
    (here / "keys").mkdir()
    keys(here / "keys")
    # The proof: the project agrees with its register, and each key scores the edited project clean.
    failed = totals(here / "project" / "register.toml", here / "project" / "docs") != "0/0/0"
    print("| Key | An untouched project scores | The edited project scores |\n|---|---|---|")
    with tempfile.TemporaryDirectory() as scratch:
        for task in PROMPTS:
            write(Path(scratch) / str(task), task)
            for key in sorted((here / "keys").glob(f"{task}*.toml")):
                before, after = totals(key, here / "project" / "docs"), totals(key, Path(scratch) / str(task) / "docs")
                failed |= after != "0/0/0" or before.endswith("/0") is False
                print(f"| `{key.name}` | {before} | {after} |")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
