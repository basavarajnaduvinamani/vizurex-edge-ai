"""Changeover checks for an approved recipe's jig and first-piece framing."""

import io

from PIL import Image, ImageChops, ImageStat


def check_jig(expected: str | None, supplied: str) -> None:
    if not expected or expected != supplied.strip():
        raise ValueError("Wrong jig for this part.")


def framing_matches(capture: bytes, reference: bytes) -> bool:
    def preview(buffer):
        with Image.open(io.BytesIO(buffer)) as image:
            return image.convert("L").resize((32, 32), Image.Resampling.BILINEAR)
    distance = ImageStat.Stat(ImageChops.difference(preview(capture), preview(reference))).mean[0]
    return distance <= 32
