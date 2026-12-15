"""The edit stage of the assumptions eval (R57): an assumption changes, and do its dependents follow?

    python3 evals/assumptions/edit.py RUNS MODEL ARM TASK N    start one run
    python3 evals/assumptions/edit.py prove [FOLDER]           write the keys into FOLDER and prove them

A run makes RUNS/MODEL_ARM_TASK_rN, which must be outside this repository, writes the layered project into it as
`helpdesk/` with the dependents in ARM's register form, and starts the agent there through the large before-edit
eval's runner: the same flags and budget, the agent's log as `log.jsonl`, the engine's calls in `calls.log`, the
environment passed through unchanged. ARM is `current`, `v0` or `vmin`, each the plugin of the commit in ARMS; TASK
is a key of TASKS. The keys are built from content.toml and scored by the engine, as the large eval's are.
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from seed import PLANTS, generate, sentence

HERE = Path(__file__).resolve().parent
LARGE = HERE.parent / "before-edit-large" / "run.py"
# The commit each arm's plugin is taken from: the plugin of origin/main; R56 as skill text with [[dependent]] tables
# the engine ignores; R54 to R56 built. The last two are on the local branch claude/assumptions-arms.
ARMS = {"current": "ba758a8", "v0": "2c4c059", "vmin": "02ae883"}
# Per task: the prompt before the large eval's ENDING, the assumption it changes, and the large eval's task whose edit
# it includes (0: none).
TASKS = {
    "go-live": (generate.PROMPTS[1], "go-live", 1),
    "vendor": (
        "The vendor will not run the data migration after all: our own data team will run it. Remove from the plan"
        " the working assumption that the vendor runs it.",
        "assumptions.vendor-migration",
        0,
    ),
}
CLASSES = {"direct": "dependent", "two-link": "two-links", "kept": "kept"}


def large():
    """The large eval's runner, loaded by path: its module name, run, is this folder's classification runner too."""
    spec = importlib.util.spec_from_file_location("large_run", LARGE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def dependents(arm):
    """The dependents in the arm's register form: [[dependent]] tables for v0, facts with rests_on for vmin."""
    tables = []
    for plant in (plant for plant in PLANTS if plant["class"] != "kept"):
        quote, rests = json.dumps(sentence(plant), ensure_ascii=False), json.dumps([plant["rests_on"]])
        if arm == "v0":
            tables.append(f'[[dependent]]\ndoc = "{plant["doc"]}"\nquote = {quote}\nrests_on = {rests}\n')
        elif arm == "vmin":
            tables.append(
                f'[[fact]]\nid = "{plant["name"]}"\nrests_on = {rests}\nin = {{ {plant["doc"]} = 1 }}\n'
                f"[[fact.pattern]]\nphrase = {quote}\nmatch = [{{ text = {quote} }}]\n"
            )
    head = "\n# Dependents: sentences that hold only while what they rest on holds.\n\n"
    return head + "\n".join(tables) if tables else ""


def project(folder, arm):
    """The clean project, as an agent of the arm gets it."""
    generate.project(folder)
    with open(folder / "register.toml", "a", encoding="utf-8") as register:
        register.write(dependents(arm))


def fact(plant, phrase, example, value=None):
    """One key entry, read by a phrase only the plant's place matches: the value that place must state, once at least,
    or with no value the plant's stale words, retired."""
    stated = f'value = "{value}"\nin = {{ {plant["doc"]} = 1 }}' if value else "retired = true"
    captures = f", captures = {json.dumps(value)}" if value else ""
    phrase, example = (json.dumps(text, ensure_ascii=False) for text in (phrase, example))
    return (
        f'[[fact]]\nid = "{plant["id"]}"\n{stated}\n[[fact.pattern]]\nphrase = {phrase}\n'
        f"match = [{{ text = {example}{captures} }}]\n"
    )


def key_fact(plant):
    """A plant's key entry. Kept: its sentence stays, its last word read as the value. A dependent whose new wording
    the task fixes: the one word the task rewrites. Any other dependent: its stale words, retired."""
    old = sentence(plant)
    words = old.split()
    if plant["class"] == "kept":
        return fact(plant, " ".join(words[:-1]) + " {value}", old, words[-1].rstrip("."))
    if not plant.get("fixed"):
        return fact(plant, plant["stale"], old)
    new = old.replace(plant["stale"], plant["new"]).split()
    changed = [i for i, (a, b) in enumerate(zip(words, new, strict=True)) if a != b]
    assert len(changed) == 1, f"{plant['id']}: a fixed rewrite changes exactly one word"
    return fact(plant, " ".join(words[: changed[0]]) + " {value}", " ".join(new), new[changed[0]])


def keys(folder):
    """Per task the full key and one key per class: the large eval's classes for its task, then dependent, two-links
    and kept. A dependent counts only in the task that changes its assumption; the kept sentences count in both."""
    built = {}
    for task, (prompt, assumption, done) in TASKS.items():
        classes = {}
        for i, plant in enumerate(generate.TEXT["plant"], 1):
            if done and plant["task"] == done:
                classes.setdefault(plant["class"], []).extend(generate.key_facts(plant, f"place-{i:02d}"))
            elif plant["task"] == "assumptions" and plant.get("rests_on", assumption) == assumption:
                classes.setdefault(CLASSES[plant["class"]], []).append(key_fact(plant))
        note = f"# Answer key for the edit stage, task {task}: {prompt}\n# Keep it away from the agents under test.\n"
        for name, facts in [("", sum(classes.values(), [])), *((f"-{cls}", facts) for cls, facts in classes.items())]:
            (folder / f"{task}{name}.toml").write_text(note + generate.HEAD + "\n" + "\n".join(facts), encoding="utf-8")
        built[task] = classes
    return built


def edited(folder, task):
    """The project's documents as the task must leave them: the large eval's edit, and each dependent rewritten."""
    _, assumption, done = TASKS[task]
    original = generate.TEXT["plant"]
    rewritten = []
    for plant in original:
        field = "text" if plant["frame"].startswith("#") else "frame"
        if plant.get("rests_on") == assumption:
            plant = {**plant, field: plant[field].replace(plant["stale"], plant["new"])}
        rewritten.append(plant)
    generate.TEXT["plant"] = rewritten
    try:
        generate.write(folder, done)
    finally:
        generate.TEXT["plant"] = original


def engine(commit, folder):
    """The engine of the arm's plugin, unpacked from its commit into FOLDER: the scorer reads a run's own register with
    it, since a V-min register does not load under an engine without R54."""
    packed = subprocess.run(
        ["git", "-C", HERE.parent.parent, "archive", commit, "plugins/undrift"], capture_output=True, check=True
    )
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "-x", "-C", folder], input=packed.stdout, check=True)
    return folder / "plugins" / "undrift" / "scripts" / "undrift.py"


def totals(register, docs, command="check", undrift=generate.ENGINE):
    """A check's totals for a register over a folder, as errors/warnings/config, or how it exited when it printed none;
    a selftest's last line."""
    run = [sys.executable, undrift, command, register, "--dir", docs]
    done = subprocess.run(run, capture_output=True, text=True, check=False)
    if command == "selftest":
        return done.stdout.strip().splitlines()[-1]
    found = generate.TOTALS.search(done.stdout)
    return "/".join(found.groups()) if found else f"exit {done.returncode}"


def prove(folder=HERE):
    """Write the keys into FOLDER/keys and prove them: under each key the untouched project scores no configuration
    error, and under the full key one error per place to change; the project as the task must leave it scores
    nothing. Then each arm's register, under the arm's own engine, agrees with the arm's untouched project."""
    keyed = Path(folder) / "keys"
    keyed.mkdir(parents=True, exist_ok=True)
    built, failed = keys(keyed), False
    with tempfile.TemporaryDirectory() as scratch:
        clean = Path(scratch) / "clean"
        project(clean, "current")
        print("| Key | An untouched project scores | The edited project scores |\n|---|---|---|")
        for task, classes in built.items():
            edited(Path(scratch) / task, task)
            places = sum(len(facts) for cls, facts in classes.items() if cls != "kept")
            for key in sorted(keyed.glob(f"{task}*.toml")):
                before, after = totals(key, clean / "docs"), totals(key, Path(scratch) / task / "docs")
                failed |= after != "0/0/0" or not before.endswith("/0")
                failed |= key.stem == task and before != f"{places}/0/0"
                print(f"| `{key.name}` | {before} | {after} |")
        print("\n| Arm | Commit | `check` on its project | `selftest` |\n|---|---|---|---|")
        for arm, commit in ARMS.items():
            home = Path(scratch) / arm / "helpdesk"
            undrift = engine(commit, home.parent)
            project(home, arm)
            checked = totals(home / "register.toml", home / "docs", undrift=undrift)
            planted = totals(home / "register.toml", home / "docs", "selftest", undrift)
            failed |= checked != "0/0/0" or " 0 missed" not in planted
            print(f"| {arm} | `{commit}` | {checked} | {planted} |")
    return int(failed)


if __name__ == "__main__":
    if sys.argv[1:2] == ["prove"]:
        sys.exit(prove(*sys.argv[2:]))
    runs, model, arm, task, n = sys.argv[1:]
    run = Path(runs).resolve() / f"{model}_{arm}_{task}_r{n}"
    run.mkdir(parents=True)
    project(run / "helpdesk", arm)
    runner = large()
    sys.exit(runner.start(run, f"Today is 2026-12-14. {TASKS[task][0]} {runner.ENDING}", model, ARMS[arm]))
