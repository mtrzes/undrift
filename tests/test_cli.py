import subprocess
import sys

import pytest
from support import REGISTER, TEXTS, UNDRIFT, bounded

CLEAN = "undrift 0.1.4\nregister.toml: schema 1, 2 documents, 1 copy\n\n0 errors, 0 warnings, 0 configuration errors\n"


def run(*args, cwd):
    done = subprocess.run(
        [sys.executable, UNDRIFT, *args], cwd=cwd, capture_output=True, text=True, check=False, preexec_fn=bounded
    )
    return done.returncode, done.stdout, done.stderr


def write(folder, register=REGISTER, aliases=("plan", "summary", "ticket")):
    folder.mkdir(exist_ok=True)
    (folder / "register.toml").write_text(register)
    for alias in aliases:
        (folder / f"{alias}.md").write_text(TEXTS[alias])


def test_check_prints_the_version_and_the_register_summary(tmp_path):
    write(tmp_path)
    assert run("check", "register.toml", cwd=tmp_path) == (0, CLEAN, "")


def test_drifted_document_exits_1_and_prints_each_finding(tmp_path):
    write(tmp_path)
    drifted = TEXTS["plan"].replace("within 30 days", "within 14 days")
    drifted = drifted.replace(
        "\n## Open questions", "\n```\ngrace: within 9 days\nmode: strict\n```\n\n## Open questions"
    )
    (tmp_path / "plan.md").write_text(drifted)
    assert run("check", "register.toml", cwd=tmp_path) == (
        1,
        "undrift 0.1.4\n"
        "register.toml: schema 1, 2 documents, 1 copy\n"
        "\n"
        "error   fact-mismatch   payment-deadline   plan:5\n"
        '    matched "within 14 days", captured "14", register value "30"\n'
        "    | Invoices are paid within 14 days of receipt. The cut-over itself is tracked as question 2.\n"
        "error   fact-mismatch   payment-deadline   plan:7\n"
        '    matched "within 9 days", captured "9", register value "30"\n'
        "    | grace: within 9 days\n"
        "    | mode: strict\n"
        "\n"
        "2 errors, 0 warnings, 0 configuration errors\n",
        "",
    )


def test_report_is_utf8_whatever_the_locale(tmp_path, monkeypatch):
    write(tmp_path)
    (tmp_path / "plan.md").write_text(TEXTS["plan"].replace("within 30 days", "\u2192 within 14 days"))
    monkeypatch.setenv("PYTHONIOENCODING", "ascii")
    code, out, err = run("check", "register.toml", cwd=tmp_path)
    assert (code, err) == (1, "")
    assert "    | Invoices are paid \u2192 within 14 days of receipt." in out


def test_warning_alone_exits_0(tmp_path):
    write(tmp_path)
    (tmp_path / "plan.md").write_text(TEXTS["plan"].replace("deadline of 30 days", "deadline"))
    assert run("check", "register.toml", cwd=tmp_path) == (
        0,
        "undrift 0.1.4\n"
        "register.toml: schema 1, 2 documents, 1 copy\n"
        "\n"
        "warning fact-thin       payment-deadline   plan\n"
        "    1 occurrence (line 5), minimum 2\n"
        "\n"
        "0 errors, 1 warning, 0 configuration errors\n",
        "",
    )


def test_missing_section_exits_2_and_prints_with_the_other_findings(tmp_path):
    write(tmp_path)
    drifted = TEXTS["plan"].replace("within 30 days", "within 14 days").replace("## Working assumptions", "## Assumed")
    (tmp_path / "plan.md").write_text(drifted)
    assert run("check", "register.toml", cwd=tmp_path) == (
        2,
        "undrift 0.1.4\n"
        "register.toml: schema 1, 2 documents, 1 copy\n"
        "\n"
        "error   fact-mismatch   payment-deadline   plan:5\n"
        '    matched "within 14 days", captured "14", register value "30"\n'
        "    | Invoices are paid within 14 days of receipt. The cut-over itself is tracked as question 2.\n"
        "config  section-missing assumptions        plan\n"
        '    no heading "Working assumptions"\n'
        "\n"
        "1 error, 0 warnings, 1 configuration error\n",
        "",
    )


def test_bad_register_exits_2_with_one_message(tmp_path):
    write(tmp_path, REGISTER.replace("schema_version = 1", "schema_version = 2"))
    assert run("check", str(tmp_path / "register.toml"), cwd=tmp_path.parent) == (
        2,
        "undrift 0.1.4\n",
        "undrift: schema_version must be 1\n",
    )


def test_number_in_the_register_keeps_its_last_zero(tmp_path):
    fact = 'id = "python"\nvalue = 3.10\n[[fact.pattern]]\nphrase = "Python {value}"\n'
    example = 'match = [{ text = "Python 3.9", captures = "3.9" }]\n'
    write(tmp_path, 'schema_version = 1\ndocuments = ["plan"]\n[[fact]]\n' + fact + example)
    (tmp_path / "plan.md").write_text("It runs on Python 3.10.\n")
    code, out, err = run("check", "register.toml", cwd=tmp_path)
    assert (code, err) == (0, ""), out


def test_register_that_is_not_toml_exits_2(tmp_path):
    write(tmp_path, "schema_version = \n")
    code, out, err = run("check", "register.toml", cwd=tmp_path)
    assert (code, out, err.count("\n")) == (2, "undrift 0.1.4\n", 1)
    assert err.startswith("undrift: register.toml: Invalid value")


def test_missing_document_exits_2(tmp_path):
    write(tmp_path, aliases=("plan", "ticket"))
    assert run("check", "register.toml", cwd=tmp_path) == (
        2,
        "undrift 0.1.4\n",
        "undrift: cannot read summary.md: No such file or directory\n",
    )


def test_document_that_is_not_utf8_exits_2(tmp_path):
    write(tmp_path)
    (tmp_path / "summary.md").write_bytes(b"\xff\n")
    assert run("check", "register.toml", cwd=tmp_path) == (
        2,
        "undrift 0.1.4\n",
        "undrift: summary.md: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte\n",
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
    ("regex with two charset flags", REGISTER.replace("regex = '", "regex = '(?a)(?u)", 1)),
    ("regex as a decimal", REGISTER + '[[copy]]\nid = "wiki"\nof = "plan"\n[[copy.rule]]\nregex = 3.1\n'),
    ("arrays nested too deep", "x = " + "[" * 100_000 + "]" * 100_000 + "\n"),
]


@pytest.mark.parametrize("text", [row[1] for row in WRONG_SHAPES], ids=[row[0] for row in WRONG_SHAPES])
def test_register_of_the_wrong_shape_exits_2(tmp_path, text):
    write(tmp_path, text)
    code, out, err = run("check", "register.toml", cwd=tmp_path)
    assert (code, out, err.count("\n")) == (2, "undrift 0.1.4\n", 1)
    assert err.startswith("undrift: register.toml has the wrong shape: ")


def test_render_prints_only_the_payload(tmp_path):
    write(tmp_path / "docs")
    write(tmp_path / "kept", aliases=())
    assert run("render", "kept/register.toml", "ticket", "--dir", "docs", cwd=tmp_path) == (
        0,
        "## Open questions\n"
        "\n"
        "1. What is the refund window for billing_v2 customers?\n"
        "2. When is the cut-over date?\n"
        "   Answered 2026-11-03: the weekend of the 14th.\n",
        "",
    )


def test_render_of_an_unknown_copy_exits_2_with_one_message(tmp_path):
    write(tmp_path)
    assert run("render", "register.toml", "plan", cwd=tmp_path) == (2, "", 'undrift: "plan" is not a registered copy\n')


PLANTS = (
    "undrift 0.1.4\n"
    "caught  questions.1        item-missing\n"
    "caught  questions.2        item-missing\n"
    "caught  findings.F1        item-missing\n"
    "caught  findings.F2        item-missing\n"
    "{decisions}"
    "caught  payment-deadline   fact-mismatch\n"
    "caught  old-provider-name  retired-back\n"
    "caught  cites-question     ref-broken\n"
    "{ticket}"
    "\n"
    "{totals}\n"
)
DECISIONS = "caught  decisions.single-provider item-missing\ncaught  decisions.soft-launch item-missing\n"
TICKET = "caught  ticket             copy-stale\n"
# A copy rule that erases whatever follows the copied section's heading text, the planted word included.
SWALLOWING = """
[[copy.rule]]
regex = '^(Open questions).*'
replace = '\\1'
match = [{ text = "Open questions (2)", gives = "Open questions" }]
"""


def test_selftest_prints_each_plant_and_the_totals(tmp_path):
    write(tmp_path / "docs")
    write(tmp_path / "kept", aliases=())
    totals = "10 caught, 0 missed, 0 skipped"
    assert run("selftest", "kept/register.toml", "--dir", "docs", cwd=tmp_path) == (
        0,
        PLANTS.format(decisions=DECISIONS, ticket=TICKET, totals=totals),
        "",
    )


def test_missed_plant_exits_1(tmp_path):
    write(tmp_path, REGISTER + SWALLOWING)
    ticket = "missed  ticket             no new error for line 1\n"
    assert run("selftest", "register.toml", cwd=tmp_path) == (
        1,
        PLANTS.format(decisions=DECISIONS, ticket=ticket, totals="9 caught, 1 missed, 0 skipped"),
        "",
    )


def test_skipped_plant_alone_exits_0(tmp_path):
    write(tmp_path)
    (tmp_path / "ticket.md").write_text("")
    ticket = "skipped ticket             the copy holds no block that is not already stale\n"
    assert run("selftest", "register.toml", cwd=tmp_path) == (
        0,
        PLANTS.format(decisions=DECISIONS, ticket=ticket, totals="9 caught, 0 missed, 1 skipped"),
        "",
    )


def test_selftest_with_a_missing_section_exits_2_after_the_plants(tmp_path):
    write(tmp_path)
    (tmp_path / "plan.md").write_text(TEXTS["plan"].replace("## Working assumptions", "## Assumed"))
    decisions = (
        "skipped decisions.single-provider the section did not resolve\n"
        "skipped decisions.soft-launch the section did not resolve\n"
    )
    assert run("selftest", "register.toml", cwd=tmp_path) == (
        2,
        PLANTS.format(decisions=decisions, ticket=TICKET, totals="8 caught, 0 missed, 2 skipped"),
        "undrift: check reports a configuration error, so the selftest is incomplete\n",
    )


# The scope record (R50) and the lookup before an edit (R51).

SOURCES = """
[[source]]
alias = "plan"
path = "docs/plan.md"
[[source]]
alias = "summary"
path = "notes/summary.md"
[[source]]
alias = "ticket"
at = "the tracker, ticket 12"
"""


def scattered(folder):
    # The clean set as a project keeps it: two documents in folders of their own, the fetched copy beside the register.
    write(folder, REGISTER + SOURCES, aliases=("ticket",))
    for alias, sub in (("plan", "docs"), ("summary", "notes")):
        (folder / sub).mkdir()
        (folder / sub / f"{alias}.md").write_text(TEXTS[alias])


def test_source_path_is_read_in_place(tmp_path):
    scattered(tmp_path)
    assert run("check", "register.toml", cwd=tmp_path) == (0, CLEAN, "")


def test_dir_reads_every_alias_from_the_folder_whatever_its_source(tmp_path):
    scattered(tmp_path)
    write(tmp_path / "round")
    (tmp_path / "docs" / "plan.md").write_text("")
    assert run("check", "register.toml", "--dir", "round", cwd=tmp_path) == (0, CLEAN, "")


def test_where_prints_each_entry_and_its_places_and_reads_no_copy(tmp_path):
    write(tmp_path, aliases=("plan", "summary"))
    assert run("where", "register.toml", "plan:5", cwd=tmp_path) == (
        0,
        "undrift 0.1.4\n"
        'fact    payment-deadline   value "30", minimum plan 2, summary 1\n'
        '    plan:5       matched "within 30 days"\n'
        '    plan:26      matched "deadline of 30 days"\n'
        '    summary:3    matched "within 30 days"\n'
        'item    questions.2        key "cut-over date"\n'
        "    plan:10      the item, in copy ticket\n"
        '    plan:5       cited: matched "question 2"\n'
        '    summary:5    cited: matched "question 2"\n'
        "\n"
        "2 entries\n",
        "",
    )


def test_where_of_a_place_no_entry_reads_exits_0(tmp_path):
    write(tmp_path)
    assert run("where", "register.toml", "plan:1", cwd=tmp_path) == (0, "undrift 0.1.4\n0 entries\n", "")


def test_where_of_one_entry_counts_it_in_the_singular(tmp_path):
    write(tmp_path)
    expected = "undrift 0.1.4\nfact    old-provider-name  retired\n\n1 entry\n"
    assert run("where", "register.toml", "old-provider-name", cwd=tmp_path) == (0, expected, "")


def test_where_of_a_target_that_names_nothing_exits_2(tmp_path):
    write(tmp_path)
    assert run("where", "register.toml", "deadline", cwd=tmp_path) == (
        2,
        "undrift 0.1.4\n",
        'undrift: "deadline" names no fact, no item (list.id) and no place (alias:line)\n',
    )


def test_no_copies_checks_the_documents_and_reads_no_copy(tmp_path):
    write(tmp_path, aliases=("plan", "summary"))
    assert run("check", "register.toml", "--no-copies", cwd=tmp_path) == (
        0,
        "undrift 0.1.4\nregister.toml: schema 1, 2 documents, copies not read\n\n"
        "0 errors, 0 warnings, 0 configuration errors\n",
        "",
    )
    code, out, err = run("selftest", "register.toml", "--no-copies", cwd=tmp_path)
    assert (code, err, "ticket" in out) == (0, "", False)
    assert run("selftest", "register.toml", cwd=tmp_path)[::2] == (
        2,
        "undrift: cannot read ticket.md: No such file or directory\n",
    )
