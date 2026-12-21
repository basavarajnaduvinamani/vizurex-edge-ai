"""Locate the shared network policy when running from a checkout."""

import sys
from pathlib import Path


def add_repo_root() -> None:
    root = Path(__file__).resolve().parents[2]
    if not (root / "backend" / "network.py").is_file():
        raise RuntimeError("Plant mode requires the VisureX checkout with backend/network.py")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
