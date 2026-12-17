"""Lay the assumptions eval (R61) over the large before-edit project: python3 evals/assumptions/seed.py [FOLDER]

content.toml here adds a working assumption to the plan and its register, and one sentence in a block of its own per
plant. Importing this module lays them over generate.py's text, in memory, so the large eval's files do not change.
Run as a script, it writes project/ and keys/ into FOLDER (default: here), proves them as generate.py does, then
proves the hand key: the engine finds each plant's sentence in exactly one place, in its own document, and no two
plants share a place. It prints the key and exits 1 unless every proof holds.
"""

import json
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "before-edit-large"))
import generate  # noqa: E402

LAYER = tomllib.loads((HERE / "content.toml").read_text(encoding="utf-8"))
PLANTS = [{**plant, "task": "assumptions"} for plant in LAYER["plant"]]
generate.TEXT["plant"] += PLANTS
generate.TEXT["plan"].insert(
    [s["heading"] for s in generate.TEXT["plan"]].index(LAYER["section"]["after"]) + 1, LAYER["section"]
)
generate.TEXT["register"] = LAYER["register"]


def sentence(plant):
    return plant["text"] if plant["frame"].startswith("#") else plant["frame"].removeprefix("- ")


def places(quotes, docs):
    """Per quote, the set of alias:line where the engine finds it: each quote a retired phrase, read by `check`."""
    facts = [
        f'[[fact]]\nid = "q{i}"\nretired = true\n[[fact.pattern]]\nphrase = {json.dumps(quote, ensure_ascii=False)}\n'
        f"match = [{{ text = {json.dumps(quote, ensure_ascii=False)} }}]\n"
        for i, quote in enumerate(quotes)
    ]
    with tempfile.TemporaryDirectory() as scratch:
        register = Path(scratch) / "quotes.toml"
        register.write_text(generate.HEAD + "\n" + "\n".join(facts), encoding="utf-8")
        run = [sys.executable, generate.ENGINE, "check", register, "--dir", docs]
        done = subprocess.run(run, capture_output=True, text=True, check=False)
    if done.returncode == 2:
        sys.exit(f"undrift could not read the quotes:\n{done.stderr}{done.stdout}")
    found = [set() for _ in quotes]
    for line in done.stdout.splitlines():  # a finding's first line: severity, code, entry, alias:line
        severity, code, entry, place = (line.split() + ["", "", "", ""])[:4]
        if (severity, code) == ("error", "retired-back"):
            found[int(entry[1:])].add(place)
    return found


def key(docs):
    """The hand key: per plant its one place as alias:line (None unless the engine finds exactly one), and the plant."""
    found = places([sentence(plant) for plant in PLANTS], docs)
    return [(next(iter(at)) if len(at) == 1 else None, plant) for plant, at in zip(PLANTS, found, strict=True)]


def main(folder=HERE):
    failed = generate.main(Path(folder))
    held = key(Path(folder) / "project" / "docs")
    print("\n| Plant | Place | Class | Rests on | Sentence |\n|---|---|---|---|---|")
    for place, plant in held:
        kind = plant["class"] + (f" via {plant['via']}" if "via" in plant else "")
        print(f"| {plant['id']} | {place} | {kind} | {plant.get('rests_on', '')} | {sentence(plant)} |")
    at = [place for place, _ in held]
    failed |= None in at or len(set(at)) < len(at)
    failed |= any(place.split(":")[0] != plant["doc"] for place, plant in held if place)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
