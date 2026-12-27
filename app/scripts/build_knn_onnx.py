"""Build static/reviewer/knn_min.onnx: the nearest-neighbour step of the browser live run.

out[m] = min_n (bn[n] - 2 * q[m] . b[n]) for queries q [M, D], bank b [N, D], bn [N] = |b[n]|^2.
Cosine (unit vectors, bn = 0): distance = 1 + out / 2.  L2: distance = sqrt(max(0, |q|^2 + out)).
The browser runs it on WebGPU, or WASM, in bank chunks. Usage: python app/scripts/build_knn_onnx.py
"""
from pathlib import Path

import onnx
from onnx import TensorProto, helper

DEST = Path(__file__).resolve().parents[1] / "visurex_app/static/reviewer/knn_min.onnx"


def build():
    q = helper.make_tensor_value_info("q", TensorProto.FLOAT, ["M", "D"])
    b = helper.make_tensor_value_info("b", TensorProto.FLOAT, ["N", "D"])
    bn = helper.make_tensor_value_info("bn", TensorProto.FLOAT, ["N"])
    out = helper.make_tensor_value_info("min", TensorProto.FLOAT, ["M"])
    nodes = [helper.make_node("Gemm", ["q", "b", "bn"], ["s"], alpha=-2.0, beta=1.0, transB=1),
             helper.make_node("ReduceMin", ["s"], ["min"], axes=[1], keepdims=0)]
    graph = helper.make_graph(nodes, "knn_min", [q, b, bn], [out])
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)], producer_name="visurex")
    model.ir_version = 8
    onnx.checker.check_model(model)
    return model


if __name__ == "__main__":
    DEST.write_bytes(build().SerializeToString())
    print(DEST, DEST.stat().st_size)
