"""Versioned numeric evidence for reviewer pages."""
from functools import lru_cache
import json
from pathlib import Path


@lru_cache(maxsize=1)
def load_results():
    return json.loads(Path(__file__).with_name("results.json").read_text(encoding="utf-8"))
