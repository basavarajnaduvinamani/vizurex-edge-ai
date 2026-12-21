"""Deduplicate normalized JPEGs by SHA-256 without exposing capture paths."""

import hashlib
import io
from pathlib import Path
from threading import Lock
from uuid import uuid4

IMAGE_WRITE = Lock()

from PIL import Image


def store_image(root: Path, source: bytes) -> tuple[str, Path]:
    stream = io.BytesIO()
    with Image.open(io.BytesIO(source)) as image:
        image.convert("RGB").save(stream, format="JPEG", quality=95)
    data = stream.getvalue()
    digest = hashlib.sha256(data).hexdigest()
    target = root / "sha256" / digest[:2] / f"{digest}.jpg"
    target.parent.mkdir(parents=True, exist_ok=True)
    with IMAGE_WRITE:
        if not target.exists():
            temporary = target.with_name(f".{uuid4().hex}.jpg")
            try:
                temporary.write_bytes(data)
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
    return digest, target
