#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Convert a model to C arrays: software/nn/models/<model>.c and .h.

Run tools/golden.py first: the test inputs and results come from its files.
"""
import math
import pathlib
import sys

import numpy as np
import tflite

TEST_INPUTS = 4  # NN_TEST_INPUTS in software/nn/nn.h
NAMES = {v: k for k, v in vars(tflite.BuiltinOperator).items()
         if isinstance(v, int)}


def quantize_multiplier(scale):
    """Return (m, s) with scale = m * 2^(s - 31) and 2^30 <= m < 2^31."""
    fraction, shift = math.frexp(scale)
    multiplier = math.floor(fraction * 2**31 + 0.5)
    if multiplier == 2**31:
        multiplier //= 2
        shift += 1
    assert -31 <= shift <= 0, f"scale {scale} is out of range"
    return multiplier, shift


def checksum(data):
    """32-bit FNV-1a hash of the bytes."""
    h = 0x811C9DC5
    for byte in data:
        h = ((h ^ byte) * 0x01000193) & 0xFFFFFFFF
    return h


def array(ctype, name, data):
    """Return the C text of a constant array, aligned to a word."""
    items = [str(int(v)) for v in np.asarray(data).reshape(-1)]
    lines = [", ".join(items[i:i + 16]) for i in range(0, len(items), 16)]
    body = ",\n".join("    " + line for line in lines)
    return (f"static const {ctype} {name}[{len(items)}]\n"
            f"    __attribute__((aligned(4))) = {{\n{body}}};\n")


def main(path):
    path = pathlib.Path(path)
    model = tflite.Model.GetRootAsModel(path.read_bytes(), 0)
    graph = model.Subgraphs(0)
    name = path.stem

    def values(n, dtype):
        tensor = graph.Tensors(n)
        raw = model.Buffers(tensor.Buffer()).DataAsNumpy()
        return np.frombuffer(raw.tobytes(), dtype).reshape(
            tensor.ShapeAsNumpy())

    def golden(n):
        """The first golden values of tensor n, one row for each input."""
        size = int(np.prod(graph.Tensors(n).ShapeAsNumpy()))
        data = np.fromfile(f"golden/{name}/t{n}.bin", np.int8,
                           count=size * TEST_INPUTS)
        return data.reshape(TEST_INPUTS, size)

    arrays, layers, tensors = [], [], []
    for i in range(graph.OperatorsLength()):
        op = graph.Operators(i)
        kind = NAMES[model.OperatorCodes(op.OpcodeIndex()).BuiltinCode()]
        if kind != "FULLY_CONNECTED":
            sys.exit(f"convert: operator {i}: {kind} is not supported yet")
        x, w, b = (int(n) for n in op.InputsAsNumpy())
        y = int(op.OutputsAsNumpy()[0])
        qx, qw, qy = (graph.Tensors(n).Quantization() for n in (x, w, y))
        assert qw.ScaleLength() == 1 and qw.ZeroPoint(0) == 0

        weights = values(w, np.int8)
        bias = values(b, np.int32)
        in_zero, out_zero = int(qx.ZeroPoint(0)), int(qy.ZeroPoint(0))
        folded = bias - in_zero * weights.astype(np.int64).sum(axis=1)
        assert np.abs(folded).max() < 2**31
        multiplier, shift = quantize_multiplier(
            qx.Scale(0) * qw.Scale(0) / qy.Scale(0))

        opts = tflite.FullyConnectedOptions()
        opts.Init(op.BuiltinOptions().Bytes, op.BuiltinOptions().Pos)
        relu = (opts.FusedActivationFunction()
                == tflite.ActivationFunctionType.RELU)
        act_min = max(-128, out_zero) if relu else -128

        arrays += [
            array("int8_t", f"w{i}", weights),
            array("int32_t", f"b{i}", bias),
            array("int32_t", f"f{i}", folded),
            array("int32_t", f"m{i}", [multiplier]),
            array("int8_t", f"s{i}", [shift]),
        ]
        out_len, in_len = weights.shape
        layers.append(
            f"    {{NN_FULLY_CONNECTED, {in_len}, {out_len}, w{i}, b{i}, "
            f"f{i}, m{i}, s{i}, {in_zero}, {out_zero}, {act_min}, 127}},\n")
        tensors.append(y)

    first = int(graph.Inputs(0))
    sums = [checksum(golden(n)[k].tobytes())
            for k in range(TEST_INPUTS) for n in tensors]
    arrays += [
        array("int8_t", "inputs", golden(first)),
        array("int8_t", "outputs", golden(tensors[-1])),
        array("uint32_t", "checksums", sums),
        array("int", "tensors", tensors),
    ]

    note = ("// SPDX-License-Identifier: MIT\n"
            f"// Written by tools/convert.py from {path.name}. Do not edit.\n")
    out = pathlib.Path("software/nn/models")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.h").write_text(
        f"{note}\n#ifndef {name.upper()}_H\n#define {name.upper()}_H\n\n"
        f'#include "nn.h"\n\nextern const struct nn_model {name};\n\n#endif\n')
    (out / f"{name}.c").write_text(
        f'{note}\n// clang-format off\n#include "models/{name}.h"\n\n'
        + "\n".join(arrays)
        + f"\nstatic const struct nn_layer layers[{len(layers)}] = {{\n"
        + "".join(layers) + "};\n\n"
        f"const struct nn_model {name} = {{\n"
        f'    "{name}", {len(layers)}, layers, tensors, inputs, outputs, '
        "checksums};\n")
    print(f"{out}/{name}.c: {len(layers)} layers")


if __name__ == "__main__":
    main(sys.argv[1])
