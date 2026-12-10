import subprocess
import sys

import pytest
from support import REGISTER, UNDRIFT

CLEAN = "undrift 0.1.0\nregister.toml: schema 1, 2 documents, 1 copy\n\n0 errors, 0 warnings, 0 configuration errors\n"


def run(*args, cwd):
    done = subprocess.run([sys.executable, UNDRIFT, *args], cwd=cwd, capture_output=True, text=True, check=False)
    return done.returncode, done.stdout, done.stderr


def write(folder, register=REGISTER, aliases=("plan", "summary", "ticket")):
    folder.mkdir(exist_ok=True)
    (folder / "register.toml").write_text(register)
    for alias in aliases:
        (folder / f"{alias}.md").write_text(f"# {alias}\n")


def test_check_prints_the_version_and_the_register_summary(tmp_path):
    write(tmp_path)
    assert run("check", "register.toml", cwd=tmp_path) == (0, CLEAN, "")


def test_dir_names_the_document_folder(tmp_path):
    write(tmp_path / "docs")
    write(tmp_path / "kept", aliases=())
    assert run("check", "kept/register.toml", "--dir", "docs", cwd=tmp_path) == (0, CLEAN, "")


def test_bad_register_exits_2_with_one_message(tmp_path):
    write(tmp_path, REGISTER.replace("schema_version = 1", "schema_version = 2"))
    assert run("check", str(tmp_path / "register.toml"), cwd=tmp_path.parent) == (
        2,
        "undrift 0.1.0\n",
        "undrift: schema_version must be 1\n",
    )


def test_register_that_is_not_toml_exits_2(tmp_path):
    write(tmp_path, "schema_version = \n")
    code, out, err = run("check", "register.toml", cwd=tmp_path)
    assert (code, out, err.count("\n")) == (2, "undrift 0.1.0\n", 1)
    assert err.startswith("undrift: register.toml: Invalid value")


def test_missing_document_exits_2(tmp_path):
    write(tmp_path, aliases=("plan", "ticket"))
    assert run("check", "register.toml", cwd=tmp_path) == (
        2,
        "undrift 0.1.0\n",
        "undrift: cannot read summary.md: No such file or directory\n",
    )


WRONG_SHAPES = [
    (
        "pattern as one table",
        REGISTER.replace('[[fact.pattern]]\nphrase = "Acme Pay"', '[fact.pattern]\nphrase = "Acme Pay"'),
    ),
    (
        "section as one table",
        'schema_version = 1\ndocuments = ["plan"]\n[section]\nid = "s"\ndoc = "plan"\nheading = "H"\n',
    ),
    ("key as a number", REGISTER.replace('key = "refund window"', "key = 5")),
]


@pytest.mark.parametrize("text", [row[1] for row in WRONG_SHAPES], ids=[row[0] for row in WRONG_SHAPES])
def test_register_of_the_wrong_shape_exits_2(tmp_path, text):
    write(tmp_path, text)
    code, out, err = run("check", "register.toml", cwd=tmp_path)
    assert (code, out, err.count("\n")) == (2, "undrift 0.1.0\n", 1)
    assert err.startswith("undrift: register.toml has the wrong shape: ")
