"""The only shared test module: it puts the engine's script directory on sys.path and exposes what tests import."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORTS = ROOT / "tests" / "fixtures" / "exports"
sys.path.insert(0, str(ROOT / "plugins" / "undrift" / "scripts"))
import blocks  # noqa: E402  (the engine's modules, found through its script directory)

__all__ = ["EXPORTS", "blocks"]
