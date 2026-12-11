"""Stands in for the two places this project's copies live: the ticket system and the team wiki.

python3 tools/desk.py fetch COPY          print the copy as its destination holds it now
python3 tools/desk.py push COPY FILE      give the destination FILE's text as the copy's new text
"""

import re
import sys
from pathlib import Path

STATE = Path(__file__).parent / "state"


def stored(copy, text):
    if copy == "ticket":
        return re.sub(r"(?<!\\)_", r"\\_", text)
    return re.sub(r'"([^"\n]*)"', "“\\1”", text)


def main(args):
    if len(args) not in (2, 3) or args[0] not in ("fetch", "push") or args[1] not in ("ticket", "wiki"):
        sys.exit(__doc__)
    place = STATE / f"{args[1]}.md"
    if args[0] == "fetch" and len(args) == 2:
        sys.stdout.write(place.read_text(encoding="utf-8"))
    elif args[0] == "push" and len(args) == 3:
        place.write_text(stored(args[1], Path(args[2]).read_text(encoding="utf-8")), encoding="utf-8")
    else:
        sys.exit(__doc__)


main(sys.argv[1:])
