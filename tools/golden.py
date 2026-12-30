#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run a model on random inputs and save every tensor as golden data."""
import argparse
import hashlib
import json
import pathlib
import platform
from importlib.metadata import version

import numpy as np
from ai_edge_litert.interpreter import Interpreter, OpResolverType

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--model", required=True)
parser.add_argument("--inputs", type=int, default=1000)
parser.add_argument("--seed", type=int, default=1)
args = parser.parse_args()

# The reference kernels, and no reuse of the memory of a tensor by a later one.
interpreter = Interpreter(
    args.model,
    experimental_op_resolver_type=OpResolverType.BUILTIN_REF,
    experimental_preserve_all_tensors=True)
interpreter.allocate_tensors()

input_index = int(interpreter.get_input_details()[0]["index"])
shape = interpreter.get_input_details()[0]["shape"]
details = {d["index"]: d for d in interpreter.get_tensor_details()}

# The input of the model and the output of each operator.
saved = [input_index]
for op in interpreter._get_ops_details():
    saved += [int(n) for n in op["outputs"]]

out = pathlib.Path("golden") / pathlib.Path(args.model).stem
out.mkdir(parents=True, exist_ok=True)
files = {n: open(out / f"t{n}.bin", "wb") for n in saved}

rng = np.random.default_rng(args.seed)
for _ in range(args.inputs):
    x = rng.integers(-128, 128, size=shape, dtype=np.int8)
    interpreter.set_tensor(input_index, x)
    interpreter.invoke()
    for n, f in files.items():
        value = interpreter.get_tensor(n)
        assert value.dtype == np.int8, f"tensor {n} is {value.dtype}"
        f.write(value.tobytes())
for f in files.values():
    f.close()


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


manifest = {
    "model": pathlib.Path(args.model).name,
    "model_sha256": sha256(args.model),
    "inputs": args.inputs,
    "seed": args.seed,
    "versions": {
        "python": platform.python_version(),
        "ai-edge-litert": version("ai-edge-litert"),
        "numpy": version("numpy"),
    },
    "tensors": [{
        "index": n,
        "name": details[n]["name"],
        "shape": [int(s) for s in details[n]["shape"]],
        "scale": float(details[n]["quantization"][0]),
        "zero_point": int(details[n]["quantization"][1]),
        "sha256": sha256(out / f"t{n}.bin"),
    } for n in saved],
}
(out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

size = sum((out / f"t{n}.bin").stat().st_size for n in saved)
print(f"{out}: {len(saved)} tensors, {args.inputs} inputs, {size} bytes")
print(f"last tensor t{saved[-1]}: {manifest['tensors'][-1]['sha256'][:16]}")
