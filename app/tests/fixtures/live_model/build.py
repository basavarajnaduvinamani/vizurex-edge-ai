"""Build a tiny stand-in for static/demo/mvtec_screw/model/ (tests only; not the real model).

encoder.onnx: image [1,3,28,28] -> 14 px patch conv -> patches [1,4,8]. bank.bin: 24 x 8 float32,
split into two .partN chunks with sha256 so the chunked download path is exercised. Scores use the
same rule as the browser: cosine distance to the nearest bank patch, max over patches.
Run: python app/tests/fixtures/live_model/build.py  (needs onnx, onnxruntime, numpy, Pillow)
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
from onnx import TensorProto, helper, numpy_helper
from PIL import Image

HERE = Path(__file__).parent
PACK = HERE.parents[2] / "visurex_app/static/demo/mvtec_screw"
SIZE, PATCH, DIM = 28, 14, 8
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]
rng = np.random.default_rng(0)

weight = rng.normal(size=(DIM, 3, PATCH, PATCH)).astype(np.float32) / 40
graph = helper.make_graph(
    [helper.make_node("Conv", ["image", "w"], ["c"], strides=[PATCH, PATCH]),
     helper.make_node("Reshape", ["c", "shape"], ["r"]),
     helper.make_node("Transpose", ["r"], ["patches"], perm=[0, 2, 1])],
    "fixture_encoder",
    [helper.make_tensor_value_info("image", TensorProto.FLOAT, [1, 3, SIZE, SIZE])],
    [helper.make_tensor_value_info("patches", TensorProto.FLOAT, [1, (SIZE // PATCH) ** 2, DIM])],
    [numpy_helper.from_array(weight, "w"), numpy_helper.from_array(np.array([1, DIM, -1], np.int64), "shape")])
model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)])
model.ir_version = 8
(HERE / "encoder.onnx").write_bytes(model.SerializeToString())
session = ort.InferenceSession(str(HERE / "encoder.onnx"))


def tensor(path):
    image = Image.open(path).convert("RGB").resize((SIZE, SIZE), Image.BILINEAR)
    x = (np.asarray(image, np.float32) / 255 - MEAN) / STD
    return x.transpose(2, 0, 1)[None].astype(np.float32)


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


bank = unit(rng.normal(size=(24, DIM)).astype(np.float32))
bank_bytes = bank.astype("<f4").tobytes()
half = len(bank_bytes) // 2
parts = []
for i, chunk in enumerate((bank_bytes[:half], bank_bytes[half:])):
    name = f"bank.bin.part{i}"
    (HERE / name).write_bytes(chunk)
    parts.append(dict(file=name, sha256=hashlib.sha256(chunk).hexdigest(), bytes=len(chunk)))


def score(path):
    patches = unit(session.run(None, {"image": tensor(path)})[0][0])
    return float((1 - patches @ bank.T).min(1).max())


samples = sorted(p.stem for p in PACK.glob("*.json") if p.name != "calibration.json")
scores = {s: score(PACK / json.loads((PACK / (s + ".json")).read_text())["original"]) for s in samples}
threshold = float(np.median(list(scores.values())))
enc = (HERE / "encoder.onnx").read_bytes()
(HERE / "bank.json").write_text(json.dumps(dict(
    note="Test fixture, not the real model.",
    encoder=dict(file="encoder.onnx", sha256=hashlib.sha256(enc).hexdigest(), bytes=len(enc)),
    bank=dict(file="bank.bin", sha256=hashlib.sha256(bank_bytes).hexdigest(), bytes=len(bank_bytes), parts=parts),
    shape=[24, DIM], dtype="float32", patch_grid=[SIZE // PATCH, SIZE // PATCH], output="patches",
    metric="cosine", aggregation=dict(rule="max"), threshold=threshold,
    preprocess=dict(resize=SIZE, crop=None, mean=MEAN, std=STD, interpolation="bilinear")), indent=2) + "\n")
(HERE / "parity.json").write_text(json.dumps(dict(rows=[
    dict(sample=s, recorded=round(v, 6), onnx=round(v, 6), abs_diff=0.0) for s, v in scores.items()]), indent=2) + "\n")
(HERE / "expected.json").write_text(json.dumps(scores, indent=2, sort_keys=True) + "\n")
print(threshold, scores)
