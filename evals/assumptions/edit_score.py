"""Score edit runs of the assumptions eval (R61): python3 evals/assumptions/edit_score.py RUNS

RUNS holds one folder per run, as edit.py makes them: MODEL_ARM_TASK_rN with the edited project as `helpdesk/`, the
agent's log as `log.jsonl` and the engine's record of its calls as `calls.log`. A run is scored by totals lines of the
engine and by nothing an agent wrote: `check` under the task's key and each of its class keys, both written afresh
from content.toml, and under the run's own register, read by the arm's own engine. Then per arm and task, and per arm
over both tasks against the threshold written before any run.
"""

import json
import sys
import tempfile
from pathlib import Path

from edit import ARMS, TASKS, generate, keys, large

DEPENDENT = ("dependent", "two-links")  # the class keys whose errors are dependents left stale
YESNO = ("skill", "where")  # the per-run columns shown as yes or no
MARGIN = 3  # fewer runs with a stale dependent V-min needs than v0, so equal arms rarely pass by chance


def main(runs):
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch)
        keys(folder)
        engines = {}
        for arm, commit in ARMS.items():  # a V-min register does not load under an engine without R56
            engines[arm] = large().unpack(commit, folder / arm)
        rows = {}  # (arm, task) -> one dict per run
        for task in TASKS:
            classes = sorted(key.stem[len(task) + 1 :] for key in folder.glob(f"{task}-*.toml"))
            print(f"\nTask {task}, each cell errors/warnings/config\n")
            print(f"| Run | Key | Own register | {' | '.join(classes)} | Skill loaded | Ran `where` | Cost |")
            print("|---|---|---|" + "---|" * len(classes) + "---|---|---|")
            for run in sorted(Path(runs).glob(f"*_*_{task}_r*")):
                arm, docs = run.name.split("_")[1], run / "helpdesk" / "docs"
                key = generate.totals(folder / f"{task}.toml", docs)
                own = generate.totals(run / "helpdesk" / "register.toml", docs, undrift=engines[arm])
                by_class = {cls: generate.totals(folder / f"{task}-{cls}.toml", docs) for cls in classes}
                calls = (run / "calls.log").read_text().split() if (run / "calls.log").exists() else []
                log = run / "log.jsonl"
                events = (
                    [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
                )
                if not any(e.get("type") == "result" for e in events):  # cut off: not scored, delete and repeat
                    print(f"| {run.name} | unfinished: no result in log.jsonl, delete the folder and repeat the run |")
                    continue
                used = [part for e in events if e.get("type") == "assistant" for part in e["message"]["content"]]
                row = {
                    "complete": key == "0/0/0",
                    "dependent": sum(count(by_class[cls], 0) for cls in DEPENDENT),
                    "two-links": count(by_class["two-links"], 0),
                    "stale": count(by_class["dependent"], 0) + count(by_class["two-links"], 0) > 0,
                    "kept": count(by_class["kept"], 0) + count(by_class["kept"], 1),
                    "own": own == "0/0/0",
                    "skill": any(part.get("name") == "Skill" for part in used),
                    "where": "where" in calls,
                    "cost": sum(e.get("total_cost_usd", 0) for e in events if e.get("type") == "result"),
                }
                rows.setdefault((arm, task), []).append(row)
                cells = " | ".join([*(by_class[cls] for cls in classes), *("yes" if row[k] else "no" for k in YESNO)])
                print(f"| {run.name} | {key} | {own} | {cells} | ${row['cost']:.2f} |")
    names = {"complete": "Complete edits", "stale": "Runs with a stale dependent", "dependent": "Dependent errors"}
    names |= {"two-links": "Two-link errors", "kept": "Kept errors", "own": "Own register clean"}
    names |= {"skill": "Skill loaded", "where": "Ran `where`"}
    print(f"\n| Arm | Task | Runs | {' | '.join(names.values())} | Cost per run |\n|---|---|---|" + "---|" * 9)
    for (arm, task), each in sorted(rows.items()):
        sums = {name: sum(row[name] for row in each) for name in each[0]}
        cells = [str(sums[name]) for name in names]
        print(f"| {arm} | {task} | {len(each)} | {' | '.join(cells)} | ${sums['cost'] / len(each):.2f} |")
    pooled = {arm: [row for (each, _), runs in rows.items() if each == arm for row in runs] for arm in ARMS}
    if not all(pooled.values()):
        print("\nThreshold: not judged, an arm has no run.")
        return
    for task in TASKS:  # read per task too: go-live tests `where`, vendor the load stop
        stale = {arm: sum(row["stale"] for row in rows.get((arm, task), [])) for arm in ARMS}
        print(f"\n{task}: runs with a stale dependent {stale}.")
    dep = {arm: sum(row["dependent"] for row in pooled[arm]) for arm in ARMS}
    stale = {arm: sum(row["stale"] for row in pooled[arm]) for arm in ARMS}
    kept = {arm: sum(row["kept"] for row in pooled[arm]) for arm in ARMS}
    print(f"\nOver both tasks: dependent errors {dep}, runs with a stale dependent {stale}, kept errors {kept}.")
    gap = stale["v0"] - stale["vmin"]
    rest = dep["vmin"] <= dep["current"] / 2 and kept["vmin"] <= kept["current"]
    verdict = "holds" if rest and gap >= MARGIN else "not separated from v0" if rest and gap > 0 else "fails"
    print(
        f"Threshold, V-min's dependent errors at most half of current's, at least {MARGIN} fewer runs with a stale"
        f" dependent than v0, kept no more than current's: {verdict}."
    )


def count(cell, at):
    """One number of an errors/warnings/config cell: 0 errors, 1 warnings."""
    return int(cell.split("/")[at])


if __name__ == "__main__":
    main(sys.argv[1])
