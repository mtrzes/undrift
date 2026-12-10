#!/usr/bin/env python3
"""Print the blocks of a Markdown export, one per line: line, kind, level, n, text. The R49 gate tool: read the
output against the export and confirm the block model holds before any check relies on it.

    uv run python dev/dump_blocks.py <export.md>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins" / "undrift" / "scripts"))
import blocks  # noqa: E402  (the engine's own parser, found through its script directory)


def main(argv):
    if len(argv) != 1:
        print("usage: dump_blocks.py <file.md>", file=sys.stderr)
        return 2
    for block in blocks.parse(Path(argv[0]).read_text(encoding="utf-8")):
        n = "" if block.n is None else block.n
        print(f"{block.line:>5}  {block.kind:<7} {block.level:>2} {n:>3}  {block.text!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
