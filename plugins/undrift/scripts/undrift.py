#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check that documents still agree with what their register says (R8, R28-R30, R51)."""

import argparse
import sys
import tomllib
from decimal import Decimal
from pathlib import Path

# The sibling modules are found by path, even when Python runs without the script's folder on sys.path (safe-path mode).
sys.path.insert(0, str(Path(__file__).resolve().parent))
import blocks  # noqa: E402
import checks  # noqa: E402
import register  # noqa: E402
import selftest  # noqa: E402

VERSION = "0.1.4"
TOTALS = {"error": "error", "warning": "warning", "config": "configuration error"}
OUTCOMES = ("caught", "missed", "skipped")


def load(register_path, directory, copies):
    path = Path(register_path)
    reg = register.prepare(_read(path, lambda text: tomllib.loads(text, parse_float=Decimal)))  # 3.10 stays 3.10
    folder = Path(directory) if directory else path.parent
    aliases = [*reg.get("documents", []), *(copy["id"] for copy in reg.get("copy", []) if copies)]
    # --dir replays a kept round, so it reads every alias from that folder; without it a source's path is read in place.
    paths = (
        {} if directory else {source["alias"]: source["path"] for source in reg.get("source", []) if "path" in source}
    )
    return reg, {alias: _read(folder / paths.get(alias, f"{alias}.md"), str) for alias in aliases}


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
    planted = commands.add_parser("selftest", help="plant drift for each register entry and say which are caught")
    where = commands.add_parser("where", help="print every place the register ties to a fact, an item or a line")
    for command in (check, render, planted, where):
        command.add_argument("register")
        command.add_argument("--dir", help="the folder holding <alias>.md for every document and every copy read")
    for command in (check, planted):
        command.add_argument("--no-copies", action="store_true", help="read the documents only and no copy")
    render.add_argument("copy_id")
    where.add_argument("target", help="a fact's id, an item as list.id, or a place as alias:line")
    args = parser.parse_args(argv)
    if args.command != "render":  # render's stdout is the payload and nothing else
        print(f"undrift {VERSION}")
    try:
        skipped = args.command == "where" or vars(args).get("no_copies")  # both read the documents and no copy
        reg, texts = load(args.register, args.dir, not skipped)
        if args.command == "render":
            sys.stdout.write(checks.render(reg, texts, args.copy_id))
            return 0
        docs = {alias: blocks.parse(text) for alias, text in texts.items()}
        tied = checks.where(reg, docs, args.target) if args.command == "where" else []
    except register.ConfigError as exc:
        print(f"undrift: {exc}", file=sys.stderr)
        return 2
    # A table where a list belongs, a number for a string, a regex or a nesting Python cannot take.
    except (TypeError, AttributeError, KeyError, ValueError, RecursionError) as exc:
        print(f"undrift: {args.register} has the wrong shape: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    if args.command == "where":
        for kind, entry, note, places in tied:
            print(f"{kind:<7} {entry:<18} {note}")
            for alias, line, text in places:
                print(f"    {f'{alias}:{line}':<12} {text}")
        print(("\n" if tied else "") + _count(len(tied), "entry", "entries"))
        return 0
    if skipped:
        reg["copy"] = []
    found = checks.check(reg, docs)
    if args.command == "selftest":
        plants = selftest.selftest(reg, docs)
        lines = [f"{plant.outcome:<7} {plant.entry:<18} {plant.note}" for plant in plants]
        totals = ", ".join(f"{sum(plant.outcome == outcome for plant in plants)} {outcome}" for outcome in OUTCOMES)
        print("\n".join([*lines, "", totals] if lines else [totals]))
        if exit_code(found) == 2:  # the plants above still count, and check prints what did not resolve
            print("undrift: check reports a configuration error, so the selftest is incomplete", file=sys.stderr)
            return 2
        return int(any(plant.outcome == "missed" for plant in plants))
    documents = _count(len(reg.get("documents", [])), "document")
    copies = "copies not read" if skipped else _count(len(reg.get("copy", [])), "copy", "copies")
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
    sys.stdout.reconfigure(encoding="utf-8")  # the documents are UTF-8, and the locale may not be
    sys.exit(main(sys.argv[1:]))
