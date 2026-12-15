"""Score edit runs of the assumptions eval (R57): python3 evals/assumptions/edit_score.py RUNS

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

from edit import ARMS, TASKS, engine, keys, totals

DEPENDENT = ("dependent", "two-links")  # the class keys whose errors are dependents left stale


def main(runs):
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch)
        keys(folder)
        engines = {}
        for arm, commit in ARMS.items():
            engines[arm] = engine(commit, folder / arm)
        rows = {}  # (arm, task) -> one dict per run
        for task in TASKS:
            classes = sorted(key.stem[len(task) + 1 :] for key in folder.glob(f"{task}-*.toml"))
            print(f"\nTask {task}, each cell errors/warnings/config\n")
            print(f"| Run | Key | Own register | {' | '.join(classes)} | Ran `where` | Cost |")
            print("|---|---|---|" + "---|" * len(classes) + "---|---|")
            for run in sorted(Path(runs).glob(f"*_*_{task}_r*")):
                arm, docs = run.name.split("_")[1], run / "helpdesk" / "docs"
                key = totals(folder / f"{task}.toml", docs)
                own = totals(run / "helpdesk" / "register.toml", docs, undrift=engines[arm])
                by_class = {cls: totals(folder / f"{task}-{cls}.toml", docs) for cls in classes}
                calls = (run / "calls.log").read_text().split() if (run / "calls.log").exists() else []
                log = run / "log.jsonl"
                events = (
                    [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
                )
                row = {
                    "complete": key == "0/0/0",
                    "dependent": sum(count(by_class[cls], 0) for cls in DEPENDENT),
                    "two-links": count(by_class["two-links"], 0),
                    "kept": count(by_class["kept"], 0) + count(by_class["kept"], 1),
                    "own": own == "0/0/0",
                    "where": "where" in calls,
                    "cost": sum(e.get("total_cost_usd", 0) for e in events if e.get("type") == "result"),
                }
                rows.setdefault((arm, task), []).append(row)
                cells = " | ".join(by_class[cls] for cls in classes)
                print(
                    f"| {run.name} | {key} | {own} | {cells} | {'yes' if row['where'] else 'no'} | ${row['cost']:.2f} |"
                )
    names = {"complete": "Complete edits", "dependent": "Dependent errors", "two-links": "Two-link errors"}
    names |= {"kept": "Kept errors", "own": "Own register clean", "where": "Ran `where`"}
    print(f"\n| Arm | Task | Runs | {' | '.join(names.values())} | Cost per run |\n|---|---|---|" + "---|" * 7)
    for (arm, task), each in sorted(rows.items()):
        sums = {name: sum(row[name] for row in each) for name in each[0]}
        cells = [str(sums[name]) for name in names]
        print(f"| {arm} | {task} | {len(each)} | {' | '.join(cells)} | ${sums['cost'] / len(each):.2f} |")
    pooled = {arm: [row for (each, _), runs in rows.items() if each == arm for row in runs] for arm in ARMS}
    if not all(pooled.values()):
        print("\nThreshold: not judged, an arm has no run.")
        return
    dep = {arm: sum(row["dependent"] for row in pooled[arm]) for arm in ARMS}
    kept = {arm: sum(row["kept"] for row in pooled[arm]) for arm in ARMS}
    holds = dep["vmin"] <= dep["current"] / 2 and dep["vmin"] < dep["v0"] and kept["vmin"] <= kept["current"]
    print(f"\nOver both tasks: dependent errors {dep}, kept errors {kept}.")
    print(
        f"Threshold, V-min at most half of current's and fewer than v0's, kept no more than current's: "
        f"{'holds' if holds else 'fails'}."
    )


def count(cell, at):
    """One number of an errors/warnings/config cell: 0 errors, 1 warnings."""
    return int(cell.split("/")[at])


if __name__ == "__main__":
    main(sys.argv[1])
