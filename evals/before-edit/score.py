"""Score runs of the before-edit eval (R53): python3 evals/before-edit/score.py RUNS, with one folder per run in RUNS.

A run folder is named <anything>-task<N> and holds the edited project as `helpdesk/`. Each run is scored by two totals
lines of the engine, and by nothing an agent wrote: `check` under the task's answer key, and under the run's register.
"""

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


print("| Run | Answer key: errors/warnings/config | Own register: errors/warnings/config |")
print("|---|---|---|")
for run in sorted(Path(sys.argv[1]).glob("*-task[123]")):
    project = run / "helpdesk"
    key = HERE / "keys" / f"{run.name[-1]}.toml"
    print(f"| {run.name} | {totals(key, project / 'docs')} | {totals(project / 'register.toml', project / 'docs')} |")
