"""Deterministic sample drawings, following deploy/public_demo/app.py's generated washer."""

from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

SAMPLE_SIZE = (224, 224)
SAMPLE_NAMES = (
    "washer-normal", "washer-scratch", "bracket-normal", "bracket-missing-hole",
    "bushing-normal", "bushing-chipped", "retake-dark", "retake-blur",
)


def drawing(name: str) -> Image.Image:
    if name not in SAMPLE_NAMES:
        raise ValueError("Unknown sample drawing.")
    rng = Random(200)
    image = Image.new("RGB", SAMPLE_SIZE)
    image.putdata([(shade, shade, shade) for shade in (rng.randrange(62, 69) for _ in range(224 * 224))])
    canvas = ImageDraw.Draw(image)
    metal = (174, 177, 180)
    edge = (220, 220, 220)
    if name.startswith("bracket"):
        canvas.rounded_rectangle((40, 51, 184, 172), radius=4, fill=metal, outline=edge, width=3)
        for idx, (x, y) in enumerate(((62, 73), (161, 73), (62, 150), (161, 150))):
            if idx != 3 or name != "bracket-missing-hole":
                canvas.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(62, 62, 62))
    else:
        canvas.ellipse((40, 40, 184, 184), fill=metal, outline=edge, width=3)
        radius = 17 if name.startswith("bushing") else 23
        canvas.ellipse((112 - radius, 112 - radius, 112 + radius, 112 + radius),
                       fill=(62, 62, 62), outline=(120, 120, 120), width=2)
        if name == "washer-scratch":
            canvas.line((57, 73, 98, 162), fill=(245, 245, 245), width=6)
        if name == "bushing-chipped":
            canvas.polygon(((152, 52), (162, 85), (189, 72), (168, 45)), fill=(64, 64, 64))
    if name == "retake-dark":
        return ImageEnhance.Brightness(image).enhance(0.27)
    if name == "retake-blur":
        return image.filter(ImageFilter.GaussianBlur(radius=8))
    return image


def write_images(parent: Path) -> None:
    parent.mkdir(parents=True, exist_ok=True)
    for sample in SAMPLE_NAMES:
        path = parent / f"{sample}.png"
        temp = path.with_suffix(".tmp")
        drawing(sample).save(temp, format="PNG")
        temp.replace(path)
