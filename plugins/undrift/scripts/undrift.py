#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check that documents still agree with what their register says (R8, R28-R30)."""

import argparse
import sys
import tomllib
from pathlib import Path

# The sibling modules are found by path, even when Python runs without the script's folder on sys.path (safe-path mode).
sys.path.insert(0, str(Path(__file__).resolve().parent))
import blocks  # noqa: E402
import checks  # noqa: E402
import register  # noqa: E402

VERSION = "0.1.0"
TOTALS = {"error": "error", "warning": "warning", "config": "configuration error"}


def load(register_path, directory):
    path = Path(register_path)
    reg = register.prepare(_read(path, tomllib.loads))
    folder = Path(directory) if directory else path.parent
    aliases = [*reg.get("documents", []), *(copy["id"] for copy in reg.get("copy", []))]
    return reg, {alias: _read(folder / f"{alias}.md", str) for alias in aliases}


def report(findings):
    lines = []
    for finding in findings:
        where = finding.doc if finding.line is None else f"{finding.doc}:{finding.line}"
        lines += [f"{finding.severity:<7} {finding.code:<15} {finding.entry:<18} {where}", f"    {finding.note}"]
        if finding.text is not None:
            lines.append("    | " + finding.text.replace("\n", "\n    | "))  # a code block keeps its lines
    totals = ", ".join(_count(sum(f.severity == key for f in findings), word) for key, word in TOTALS.items())
    return "\n".join([*lines, "", totals] if lines else [totals])


def exit_code(findings):
    severities = {finding.severity for finding in findings}
    return 2 if "config" in severities else 1 if "error" in severities else 0


def main(argv):
    parser = argparse.ArgumentParser(prog="undrift", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="check the documents against the register")
    render = commands.add_parser("render", help="print the source text a copy should hold")
    for command in (check, render):
        command.add_argument("register")
        command.add_argument("--dir", help="the folder holding <alias>.md for every document and copy")
    render.add_argument("copy_id")
    args = parser.parse_args(argv)
    if args.command != "render":  # render's stdout is the payload and nothing else
        print(f"undrift {VERSION}")
    try:
        reg, texts = load(args.register, args.dir)
        if args.command == "render":
            sys.stdout.write(checks.render(reg, texts, args.copy_id))
            return 0
    except register.ConfigError as exc:
        print(f"undrift: {exc}", file=sys.stderr)
        return 2
    except (TypeError, AttributeError, KeyError) as exc:  # a table where a list belongs, a number for a string
        print(f"undrift: {args.register} has the wrong shape: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    found = checks.check(reg, {alias: blocks.parse(text) for alias, text in texts.items()})
    documents = _count(len(reg.get("documents", [])), "document")
    copies = _count(len(reg.get("copy", [])), "copy", "copies")
    print(f"{Path(args.register).name}: schema {reg['schema_version']}, {documents}, {copies}\n")
    print(report(found))
    return exit_code(found)


def _read(path, parse):
    try:
        return parse(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise register.ConfigError(f"cannot read {path}: {exc.strerror}") from None
    except ValueError as exc:  # text that is not UTF-8, or a register that is not TOML
        raise register.ConfigError(f"{path}: {exc}") from None


def _count(n, word, plural=None):
    return f"{n} {word if n == 1 else plural or word + 's'}"


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
