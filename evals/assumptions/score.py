"""Score classification runs of the assumptions eval (R57): python3 evals/assumptions/score.py RUNS

RUNS holds one folder per run, as run.py makes them, with the agent's picks in `helpdesk/dependents.toml`. The engine
places each pick's quote (seed.places), never a match written here. A pick is right when its quote has exactly one
place, in the document the pick names, the hand key holds a dependent there, and the pick's rests_on names that
dependent's assumption. Any other pick is false: a quote with no place or several, one under six words or holding
a brace, one on a kept sentence or on any sentence outside the key. The key and the quotes are both placed on a
project generated afresh, so a run that edited a document is scored on the documents as given; "Edited" counts the
files of the project it changed.
"""

import json
import sys
import tempfile
import tomllib
from pathlib import Path

from seed import generate, key, places

ASSUMPTIONS = {"go-live": "go-live", "assumptions.vendor-migration": "vendor"}
FOUND, FALSE = 0.70, 0.30  # the threshold, written before any run: found at least, false at most, over all runs


def main(runs):
    with tempfile.TemporaryDirectory() as scratch:
        clean = Path(scratch) / "helpdesk"
        generate.project(clean)
        keyed = key(clean / "docs")
        held = {place: plant for place, plant in keyed if plant["class"] != "kept"}
        kept = {place for place, plant in keyed if plant["class"] == "kept"}
        names = [f"{name} found | {name} false" for name in ASSUMPTIONS.values()]
        print(f"| Run | Found | False | {' | '.join(names)} | Two links found | On kept | Edited | Cost |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        totals = [0, 0, 0, 0]  # found, key, false, picks
        for run in sorted(path for path in Path(runs).iterdir() if (path / "helpdesk").is_dir()):
            row = score(run, clean, held, kept)
            totals = [a + b for a, b in zip(totals, row[0], strict=True)]
            print(f"| {run.name} | {row[0][0]}/{row[0][1]} | {row[0][2]}/{row[0][3]} | {' | '.join(row[1:])} |")
    found, false = totals[0] / max(totals[1], 1), totals[2] / max(totals[3], 1)
    holds = "holds" if found >= FOUND and false <= FALSE else "fails"
    print(f"\nAll runs: found {totals[0]}/{totals[1]} ({found:.0%}), false {totals[2]}/{totals[3]} ({false:.0%}).")
    print(f"Threshold, found at least {FOUND:.0%} and false at most {FALSE:.0%}: {holds}.")


def score(run, clean, held, kept):
    try:
        picks = tomllib.loads((run / "helpdesk" / "dependents.toml").read_text(encoding="utf-8")).get("dependent", [])
    except (OSError, ValueError):
        picks = []
    picks = [pick for pick in picks if isinstance(pick, dict)] if isinstance(picks, list) else []
    usable = [pick for pick in picks if usable_pick(pick)]
    found = places([pick["quote"].strip() for pick in usable], clean / "docs")
    at = {id(pick): where for pick, where in zip(usable, found, strict=True)}
    right, by = set(), {name: [set(), 0, 0] for name in ASSUMPTIONS}  # per assumption: found, picks, false
    false = on_kept = 0
    for pick in picks:
        where = at.get(id(pick), set())
        place = next(iter(where)) if len(where) == 1 and next(iter(where)).split(":")[0] == pick.get("doc") else None
        plant = held.get(place)
        named = pick["rests_on"] if pick in usable else []
        good = plant is not None and plant["rests_on"] in named
        right |= {place} if good else set()
        false += not good
        on_kept += place in kept
        for name in set(named) & set(ASSUMPTIONS):
            by[name][1] += 1
            if good and plant["rests_on"] == name:
                by[name][0].add(place)
            else:
                by[name][2] += 1
    cells = []
    for name, (hit, count, wrong) in by.items():
        cells += [f"{len(hit)}/{sum(p['rests_on'] == name for p in held.values())}", f"{wrong}/{count}"]
    two = [place for place, plant in held.items() if plant["class"] == "two-link"]
    files = [*(clean / "docs").glob("*.md"), clean / "register.toml"]
    given = [run / file.relative_to(clean.parent) for file in files]
    edited = sum(
        not mine.is_file() or mine.read_bytes() != file.read_bytes() for mine, file in zip(given, files, strict=True)
    )
    log = run / "log.jsonl"
    events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    cost = sum(event.get("total_cost_usd", 0) for event in events if event.get("type") == "result")
    tail = [f"{len(right & set(two))}/{len(two)}", str(on_kept), str(edited), f"${cost:.2f}"]
    return [[len(right), len(held), false, len(picks)], *cells, *tail]


def usable_pick(pick):
    """A pick the engine can place: a quote of six words or more with no brace, a doc, rests_on a list of ids."""
    quote, named = pick.get("quote"), pick.get("rests_on")
    if not (isinstance(quote, str) and isinstance(pick.get("doc"), str) and isinstance(named, list)):
        return False
    return len(quote.split()) >= 6 and not {"{", "}"} & set(quote) and all(isinstance(n, str) for n in named)


if __name__ == "__main__":
    main(sys.argv[1])
