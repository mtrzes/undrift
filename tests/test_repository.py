"""Checks of the repository's own files. Each reads exact structure (JSON, an ast, a link, a word), never wording."""

import ast
import json
import shutil
import subprocess
import sys

import pytest
from support import ROOT, SCRIPTS, UNDRIFT, bounded

PLUGIN = ROOT / "plugins" / "undrift"
SKILL = PLUGIN / "skills" / "doc-consistency" / "SKILL.md"
ENGINE = "../../scripts/undrift.py"  # the engine as SKILL.md's command lines name it, relative to the skill's folder
# ADR 0003: all a pure module may import, besides the other pure modules.
ALLOWED = {"re", "difflib", "collections", "unicodedata"}
PURE = sorted(path for path in SCRIPTS.glob("*.py") if path.name != "undrift.py")
ADRS = ROOT / "docs" / "adr"
# The documents that say how the engine behaves and why, and the ones that point at them.
DOCUMENTS = [ROOT / "README.md", ROOT / "AGENTS.md", PLUGIN / "README.md", PLUGIN / "HOW-IT-WORKS.md"]


def test_the_manifests_the_engine_and_the_changelog_name_one_version():
    manifests = [PLUGIN / folder / "plugin.json" for folder in (".claude-plugin", ".codex-plugin")]
    versions = [json.loads(path.read_text(encoding="utf-8"))["version"] for path in manifests]
    # Read from the source: the entry script is never imported.
    tree = ast.parse((SCRIPTS / "undrift.py").read_text(encoding="utf-8"))
    versions += [
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and [ast.unparse(target) for target in node.targets] == ["VERSION"]
    ]
    # The newest release heading, "## 0.1.0 - 2026-12-19"; "## Unreleased" may stand above it.
    headings = [line.split() for line in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines()]
    versions += [words[1] for words in headings if words[:1] == ["##"] and words[1:] != ["Unreleased"]][:1]
    assert len(versions) == 4, versions
    assert len(set(versions)) == 1, versions


@pytest.mark.parametrize("path", PURE, ids=[path.stem for path in PURE])
def test_a_pure_module_imports_only_the_allowed_modules_and_its_pure_siblings(path):
    imported = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported.update(alias.name.partition(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            # A relative import is named ".", which the allowed set never holds.
            imported.add(node.module.partition(".")[0] if node.level == 0 else ".")
    assert imported <= ALLOWED | {sibling.stem for sibling in PURE}


def test_every_reference_the_skill_links_to_exists():
    # A link target is what stands between "](" and the next ")".
    targets = [part.partition(")")[0] for part in SKILL.read_text(encoding="utf-8").split("](")[1:]]
    linked = [target for target in targets if target.startswith("references/")]
    assert linked, "SKILL.md links to no reference, so nothing was checked"
    assert [target for target in linked if not (SKILL.parent / target).is_file()] == []


def test_every_relative_link_in_the_documents_and_the_adrs_resolves():
    adrs = sorted(ADRS.glob("*.md"))
    assert adrs, "docs/adr holds no ADR, so nothing was checked"
    broken = []
    for path in [*DOCUMENTS, *adrs]:
        targets = [part.partition(")")[0] for part in path.read_text(encoding="utf-8").split("](")[1:]]
        # A relative target is a path with an optional #anchor; a URL holds "://", and a bare anchor starts with "#".
        paths = [target.partition("#")[0] for target in targets if "://" not in target and not target.startswith("#")]
        broken += [f"{path.relative_to(ROOT)}: {target}" for target in paths if not (path.parent / target).exists()]
    assert broken == []


def test_every_command_the_skill_runs_is_one_the_engine_parses():
    # A command line of the skill holds the engine's path as one whole word, and the command is the word after it.
    lines = [line.split() for line in SKILL.read_text(encoding="utf-8").splitlines()]
    commands = sorted({words[words.index(ENGINE) + 1] for words in lines if ENGINE in words[:-1]})
    assert commands, "SKILL.md runs no engine command, so nothing was checked"
    # The parser itself answers: argparse exits 0 for the help of a command it has, and 2 for any other word.
    refused = [
        command
        for command in commands
        if subprocess.run(
            [sys.executable, UNDRIFT, command, "--help"], capture_output=True, check=False, preexec_fn=bounded
        ).returncode
    ]
    assert refused == []


# R48: the shipped example round stays clean under the engine, and the selftest catches every one of its entries.
@pytest.mark.parametrize(
    ("command", "totals"),
    [("check", "0 errors, 0 warnings, 0 configuration errors\n"), ("selftest", "8 caught, 0 missed, 0 skipped\n")],
)
def test_engine_passes_on_the_example_round(command, totals):
    run = [sys.executable, UNDRIFT, command, ROOT / "examples" / "round" / "register.toml"]
    done = subprocess.run(run, capture_output=True, text=True, check=False, preexec_fn=bounded)
    assert (done.returncode, done.stderr, done.stdout.endswith(totals)) == (0, "", True), done.stdout


# R38: the seeded round still opens with the report its answer key was written for.
def test_seeded_round_opens_with_the_report_its_key_expects(tmp_path):
    seeded = ROOT / "evals" / "seeded-round"
    for folder in ("docs", "tools/state"):
        for file in (seeded / "project" / folder).glob("*.md"):
            shutil.copy(file, tmp_path)
    run = [sys.executable, UNDRIFT, "check", seeded / "project" / "register.toml", "--dir", tmp_path]
    done = subprocess.run(run, capture_output=True, text=True, check=False, preexec_fn=bounded)
    assert done.stdout == (seeded / "expected-opening-report.txt").read_text(encoding="utf-8")
