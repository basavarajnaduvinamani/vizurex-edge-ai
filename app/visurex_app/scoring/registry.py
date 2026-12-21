"""Load a plant recipe's immutable artifacts from a checksum-addressed directory."""

import hashlib
import json
import re
from dataclasses import dataclass
from math import isfinite
from pathlib import Path


@dataclass(frozen=True)
class Variant:
    size: int
    weights: Path
    bank: Path
    threshold: float
    likely_threshold: float


@dataclass(frozen=True)
class Bundle:
    model: str
    variants: tuple[Variant, ...]


def _verify(path: Path, expected: str) -> None:
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError("Invalid recipe file digest.")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError("Recipe asset checksum mismatch.")


def load_bundle(root: Path, digest: str) -> Bundle:
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid recipe address.")
    root = root.resolve()
    directory = (root / digest).resolve()
    if directory.parent != root:
        raise ValueError("Recipe directory escapes the configured root.")
    source = (directory / "manifest.json").resolve()
    if source.parent != directory:
        raise ValueError("Recipe manifest escapes the configured directory.")
    _verify(source, digest)
    data = json.loads(source.read_text(encoding="utf-8"))
    if data["model"] not in {"dino-knn", "patchcore"}:
        raise ValueError("Unknown plant recipe model.")

    def artifact(relative):
        path = (directory / relative).resolve()
        if path.parent != directory:
            raise ValueError("Recipe path escapes its directory.")
        _verify(path, data["files"][relative])
        return path

    variants = []
    for item in data["variants"]:
        size = item["size"]
        threshold, likely = item["threshold"], item["likely_threshold"]
        if size not in {224, 448} or not isfinite(threshold) or not isfinite(likely) or likely < threshold:
            raise ValueError("Invalid recipe size or thresholds.")
        variants.append(Variant(size, artifact(item["weights"]), artifact(item["bank"]), threshold, likely))
    sizes = [entry.size for entry in variants]
    if not sizes or sizes != sorted(set(sizes), reverse=True):
        raise ValueError("Give verified recipe variants in descending resolution order.")
    return Bundle(data["model"], tuple(variants))
