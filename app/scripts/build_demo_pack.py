"""Build a generated-only demo pack using the saved onboarding ONNX graphs."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

import numpy as np
import onnxruntime as ort
from PIL import Image

from visurex_app.demo.images import drawing

VIEWS = {
    "washer": ("washer-normal", "washer-scratch"),
    "bracket": ("bracket-normal", "bracket-missing-hole"),
    "bushing": ("bushing-normal", "bushing-chipped"),
}
ENCODER = "dinov2-vits14.onnx"
SCORER = "score.onnx"
MEAN = np.asarray([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.asarray([0.229, 0.224, 0.225], dtype=np.float32)


def file_sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def tensor(image: Image.Image):
    values = np.asarray(image, dtype=np.float32) / 255
    return np.ascontiguousarray(((values - MEAN) / STD).transpose(2, 0, 1)[None])


def jitter(name: str, seed: int):
    rng = np.random.default_rng(seed)
    dx, dy = rng.integers(-5, 6, size=2)
    delta = rng.integers(-9, 10)
    image = drawing(name).transform((224, 224), Image.Transform.AFFINE, (1, 0, int(dx), 0, 1, int(dy)),
                                    fillcolor=(65, 65, 65))
    base = np.asarray(image, dtype=np.int16)
    noise = rng.integers(-2, 3, size=base.shape[:2], dtype=np.int16)[..., None]
    return Image.fromarray(np.clip(base + delta + noise, 0, 255).astype(np.uint8))


def build(onnx_dir: Path, output_dir: Path) -> dict:
    output_dir.mkdir(parents=True, exist_ok=False)
    for model in (ENCODER, SCORER):
        shutil.copyfile(onnx_dir / model, output_dir / model)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    encoder = ort.InferenceSession(output_dir / ENCODER, sess_options=opts, providers=["CPUExecutionProvider"])
    matcher = ort.InferenceSession(output_dir / SCORER, sess_options=opts, providers=["CPUExecutionProvider"])

    def embed(image):
        return encoder.run(["patches"], {"image": tensor(image)})[0][0]

    def score(image, bank):
        patch_map, value = matcher.run(["distances", "score"], {"patches": embed(image), "bank": bank})
        return float(value), patch_map.tolist()

    views = {}
    for index, (name, samples) in enumerate(VIEWS.items(), 1):
        seed = index * 1000
        refs = [jitter(samples[0], seed + i) for i in range(8)]
        calibration = [jitter(samples[0], seed + 100 + i) for i in range(10)]
        bank = np.concatenate(tuple(map(embed, refs)), axis=0)
        bank_file = f"bank-{name}.f32"
        bank.astype("<f4", copy=False).tofile(output_dir / bank_file)
        values = [score(image, bank)[0] for image in calibration]
        threshold, median = (float(x) for x in np.quantile(values, (0.99, 0.5)))
        cases = {}
        for sample in samples:
            image = drawing(sample)
            filename = f"{sample}.png"
            image.save(output_dir / filename)
            value, patch_map = score(image, bank)
            cases[sample] = {"file": filename, "score": value, "patch_map": patch_map}
        views[name] = {
            "id": index, "version": 1, "bank": bank_file, "threshold": threshold,
            "likely_threshold": threshold + (threshold - median), "reference_n": len(refs),
            "calibration_n": len(calibration), "calibration_scores": values, "samples": cases,
        }
    files = {path.name: file_sha(path) for path in sorted(output_dir.iterdir())}
    manifest = {
        "schema": 1, "scope": "generated sample drawings only", "model_sha256": files[ENCODER],
        "encoder": ENCODER, "scorer": SCORER, "views": views, "files": files,
        "onnxruntime": ort.__version__,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    archive = output_dir.parent / "visurex-demo-pack-v1.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as bundle:
        for path in sorted(output_dir.iterdir()):
            bundle.write(path, path.name)
    print(json.dumps({"archive": str(archive), "bytes": archive.stat().st_size, "sha256": file_sha(archive)}))
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--onnx-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    build(args.onnx_dir, args.output_dir)


if __name__ == "__main__":
    main()
