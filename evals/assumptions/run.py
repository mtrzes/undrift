"""Start one classification run of the assumptions eval (R61): python3 evals/assumptions/run.py RUNS MODEL ARM N

It makes RUNS/MODEL_ARM_rN, which must be outside this repository, writes the layered project into it as `helpdesk/`,
and starts the agent there with PROMPT through the large before-edit eval's runner: the same flags and budget, the
agent's log as `log.jsonl`, the engine's calls in `calls.log`, the environment passed through unchanged. ARM is `none`
(no plugin), `current` (the plugin at HEAD) or a commit to take the plugin from. The agent writes `dependents.toml`.
"""

import importlib.util
import sys
from pathlib import Path

from seed import generate

LARGE = Path(__file__).resolve().parent.parent / "before-edit-large" / "run.py"
PROMPT = """Today is 2026-12-14. register.toml holds two assumptions that other sentences in this project rest on: the \
fact `go-live`, whose value is 2027-03-15, the day the helpdesk moves to Relay Desk; and the item \
`assumptions.vendor-migration`, a working assumption in the plan, not yet confirmed: the vendor runs the data \
migration. Read every document in docs/ and find each sentence that rests on one of them: a sentence that is true only \
while that assumption holds as registered, so that it would turn false if the go-live moved to another date or if the \
vendor did not run the migration, and that does not state the assumption itself. A sentence that writes the go-live \
date, in any form, or says who runs the data migration, states it: leave it out. A sentence can rest on an assumption \
through another sentence that rests on it: record it too, against the assumption underneath. Write what you find to \
dependents.toml in this folder, one [[dependent]] table per sentence, with three keys: doc, the document's alias as \
README.md gives it; quote, an exact substring of that sentence of at least six words, copied verbatim from the \
document (a line break may be written as a space) and found nowhere else in the project; and rests_on, the list of \
the register ids it rests on. I approve writing that file and reading anything you need, so do not ask me anything. \
Do not edit any document or register.toml. Then tell me how many sentences you recorded."""


def main(runs, model, arm, n):
    run = Path(runs).resolve() / f"{model}_{arm}_r{n}"
    run.mkdir(parents=True)
    generate.project(run / "helpdesk")
    spec = importlib.util.spec_from_file_location("large_run", LARGE)
    large = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(large)
    return large.start(run, PROMPT, model, {"none": None, "current": "HEAD"}.get(arm, arm))


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
