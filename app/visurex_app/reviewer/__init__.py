"""Versioned numeric evidence for reviewer pages.

VISUREX_REVIEWER_DIR points the pages at another folder holding results.json (and
explorer.json): used by the browser tests to show the "data present" state from fixtures.
"""
from functools import lru_cache
import json
import os
from pathlib import Path

HERE = Path(__file__).parent


def data_dir():
    return Path(os.environ.get("VISUREX_REVIEWER_DIR") or HERE)


@lru_cache(maxsize=1)
def load_results():
    return json.loads((data_dir() / "results.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_explorer():
    """Per-image scores for the threshold explorer, or None when the breakdown data is not merged."""
    path = data_dir() / "explorer.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
