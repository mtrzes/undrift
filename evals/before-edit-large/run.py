"""Start one run of the large before-edit eval (R53): python3 evals/before-edit-large/run.py RUNS MODEL ARM TASK N

It makes RUNS/MODEL_ARM_taskTASK_rN, which must be outside this repository, writes the project into it as `helpdesk/`,
and starts the agent there, headless, with the arm's plugin and nothing else of this repository in reach. The arm's
engine copy appends its command word to `calls.log` on every call, so the calls are counted from what the engine
received and not from what a shell line looks like. The agent's log is kept as `log.jsonl`.
"""

import subprocess
import sys
from pathlib import Path

from generate import PROMPTS, project

HERE = Path(__file__).resolve().parent
# The commit each arm's plugin is taken from.
ARMS = {"none": None, "check": "f78ee09", "where": "ee97107", "where2": "da0dbd1", "where3": "9493148"}
ENDING = (
    "Make that change in this project's documents. README.md says where everything is. I approve this change and"
    " every edit it needs, in the documents and in register.toml, so do not ask me anything: carry it through, then"
    " tell me what you changed."
)
PARSED = "    args = parser.parse_args(argv)\n"


def main(runs, model, arm, task, n):
    run = Path(runs).resolve() / f"{model}_{arm}_task{task}_r{n}"
    run.mkdir(parents=True)
    project(run / "helpdesk")
    return start(run, f"Today is 2026-12-14. {PROMPTS[int(task)]} {ENDING}", model, ARMS[arm])


def start(run, prompt, model, commit):
    """Start the agent in the run's `helpdesk/`, headless, with the plugin of `commit` (None: no plugin)."""
    command = ["claude", "-p", prompt, "--model", model]
    command += ["--permission-mode", "auto", "--setting-sources", "project", "--output-format", "stream-json"]
    command += ["--verbose", "--max-budget-usd", "8", "--disallowedTools", "WebFetch,WebSearch"]
    if commit:
        engine = unpack(commit, run)
        log = f"    open({str(run / 'calls.log')!r}, 'a').write(args.command + '\\n')\n"
        engine.write_text(engine.read_text(encoding="utf-8").replace(PARSED, PARSED + log), encoding="utf-8")
        command += ["--plugin-dir", str(run / "plugins" / "undrift")]
    with open(run / "log.jsonl", "w", encoding="utf-8") as out:
        done = subprocess.run(command, cwd=run / "helpdesk", stdin=subprocess.DEVNULL, stdout=out, check=False)
    return done.returncode


def unpack(commit, folder):
    """Unpack the plugin of `commit` into `folder`; its engine's path."""
    packed = subprocess.run(
        ["git", "-C", HERE.parent.parent, "archive", commit, "plugins/undrift"], capture_output=True, check=True
    )
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "-x", "-C", folder], input=packed.stdout, check=True)
    return folder / "plugins" / "undrift" / "scripts" / "undrift.py"


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
