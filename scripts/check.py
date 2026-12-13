"""Run the acceptance check without relying on PYTHONPATH."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from brand_doc.check import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
