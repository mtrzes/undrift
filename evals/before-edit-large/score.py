"""Score runs of the large before-edit eval (R53): python3 evals/before-edit-large/score.py RUNS

RUNS holds one folder per run, as run.py makes them: MODEL_ARM_taskN_rK with the edited project as `helpdesk/`, the
agent's log as `log.jsonl` and the engine's own record of its calls as `calls.log`. A run is scored by totals lines of
the engine and by nothing an agent wrote: `check` under the task's key, under each of its class keys, and under the
run's own register.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent.parent / "plugins" / "undrift" / "scripts" / "undrift.py"
TOTALS = re.compile(r"^(\d+) errors?, (\d+) warnings?, (\d+) configuration errors?$", re.M)


def totals(register, folder):
    done = subprocess.run(
        [sys.executable, ENGINE, "check", register, "--dir", folder], capture_output=True, text=True, check=False
    )
    found = TOTALS.search(done.stdout)
    return "/".join(found.groups()) if found else f"exit {done.returncode}"


def main(runs):
    cells = {}  # (model, arm) -> one row of counts per run
    for task in "123":
        classes = sorted(key.stem[2:] for key in (HERE / "keys").glob(f"{task}-*.toml"))
        print(f"\nTask {task}, each cell errors/warnings/config\n")
        print(f"| Run | Key | Own register | {' | '.join(classes)} |")
        print("|---|---|---|" + "---|" * len(classes))
        for run in sorted(Path(runs).glob(f"*_task{task}_r*")):
            model, arm = run.name.split("_")[:2]
            docs = run / "helpdesk" / "docs"
            key, own = totals(HERE / "keys" / f"{task}.toml", docs), totals(run / "helpdesk" / "register.toml", docs)
            by_class = [totals(HERE / "keys" / f"{task}-{cls}.toml", docs) for cls in classes]
            print(f"| {run.name} | {key} | {own} | {' | '.join(by_class)} |")
            calls = (run / "calls.log").read_text().split() if (run / "calls.log").exists() else []
            events = [json.loads(line) for line in (run / "log.jsonl").read_text(encoding="utf-8").splitlines()]
            used = [part for e in events if e.get("type") == "assistant" for part in e["message"]["content"]]
            cells.setdefault((model, arm), []).append(
                {
                    "complete": key == "0/0/0",
                    "own": own == "0/0/0",
                    "skill": any(part.get("name") == "Skill" for part in used),
                    "where": "where" in calls,
                    "check": "check" in calls,
                    "cost": sum(e.get("total_cost_usd", 0) for e in events if e.get("type") == "result"),
                }
            )
    names = {"complete": "Complete edits", "own": "Own register clean", "skill": "Skill loaded"}
    names |= {"where": "Ran `where`", "check": "Ran `check`"}
    print(f"\n| Model | Arm | {' | '.join(names.values())} | Cost per run |\n|---|---|---|---|---|---|---|---|")
    for (model, arm), rows in sorted(cells.items()):
        count = [f"{sum(row[name] for row in rows)} of {len(rows)}" for name in names]
        print(f"| `{model}` | {arm} | {' | '.join(count)} | ${sum(row['cost'] for row in rows) / len(rows):.2f} |")


if __name__ == "__main__":
    main(sys.argv[1])
