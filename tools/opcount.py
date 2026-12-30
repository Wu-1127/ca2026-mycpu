#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""List the operators of the models and count their multiply-accumulates."""
import csv
import pathlib
import sys

import numpy as np
import tflite

NAMES = {v: k for k, v in vars(tflite.BuiltinOperator).items()
         if isinstance(v, int)}
PADDINGS = {tflite.Padding.SAME: "SAME", tflite.Padding.VALID: "VALID"}
OPTIONS = {
    "FULLY_CONNECTED": tflite.FullyConnectedOptions,
    "CONV_2D": tflite.Conv2DOptions,
    "DEPTHWISE_CONV_2D": tflite.DepthwiseConv2DOptions,
    "AVERAGE_POOL_2D": tflite.Pool2DOptions,
}


def text(shape):
    """[1 25 5 64] -> 1x25x5x64"""
    return "x".join(str(n) for n in shape)


def options(op, name):
    """Return the attributes of the operator, or None if it has none."""
    if name not in OPTIONS:
        return None
    table = op.BuiltinOptions()
    opts = OPTIONS[name]()
    opts.Init(table.Bytes, table.Pos)
    return opts


def values(model, tensor, dtype):
    """Return the constant values of a tensor, such as weights or a bias."""
    raw = model.Buffers(tensor.Buffer()).DataAsNumpy()
    return np.frombuffer(raw.tobytes(), dtype).reshape(tensor.ShapeAsNumpy())


def largest_accumulator(w, bias, zero_point, name):
    """Bound |sum of w * (x - zero_point) + bias| over every int8 input x."""
    channel_axis = 3 if name == "DEPTHWISE_CONV_2D" else 0
    per_channel = np.moveaxis(w.astype(np.int64), channel_axis, 0)
    total = np.abs(per_channel).reshape(len(bias), -1).sum(axis=1)
    largest_input = max(abs(-128 - zero_point), abs(127 - zero_point))
    return int((total * largest_input + np.abs(bias.astype(np.int64))).max())


def count(path):
    """Return one row for each operator of the model."""
    model = tflite.Model.GetRootAsModel(open(path, "rb").read(), 0)
    graph = model.Subgraphs(0)
    rows = []
    for i in range(graph.OperatorsLength()):
        op = graph.Operators(i)
        name = NAMES[model.OperatorCodes(op.OpcodeIndex()).BuiltinCode()]
        inputs = op.InputsAsNumpy()
        data_tensor = graph.Tensors(int(inputs[0]))
        out_tensor = graph.Tensors(int(op.OutputsAsNumpy()[0]))
        data = data_tensor.ShapeAsNumpy()
        out = out_tensor.ShapeAsNumpy()
        data_quant = data_tensor.Quantization()
        out_quant = out_tensor.Quantization()
        data_zero = int(data_quant.ZeroPoint(0))
        out_zero = int(out_quant.ZeroPoint(0))
        w = []
        macs = 0
        if name == "FULLY_CONNECTED":
            w = graph.Tensors(int(inputs[1])).ShapeAsNumpy()
            macs = w[0] * w[1]
        elif name in ("CONV_2D", "DEPTHWISE_CONV_2D"):
            w = graph.Tensors(int(inputs[1])).ShapeAsNumpy()
            macs = w[0] * w[1] * w[2] * w[3] * out[1] * out[2]

        weight_scales = largest = ""
        if macs:
            w_tensor = graph.Tensors(int(inputs[1]))
            weight_scales = w_tensor.Quantization().ScaleLength()
            largest = largest_accumulator(
                values(model, w_tensor, np.int8),
                values(model, graph.Tensors(int(inputs[2])), np.int32),
                data_zero, name)
            assert largest < 2**31, f"op {i}: the accumulator overflows"

        stride = padding = act_min = act_max = ""
        opts = options(op, name)
        if opts:
            act_min, act_max = -128, 127
            act = opts.FusedActivationFunction()
            if act == tflite.ActivationFunctionType.RELU:
                act_min = max(act_min, out_zero)
            else:
                assert act == tflite.ActivationFunctionType.NONE
            if name != "FULLY_CONNECTED":
                stride = text([opts.StrideH(), opts.StrideW()])
                padding = PADDINGS[opts.Padding()]

        rows.append({
            "model": pathlib.Path(path).stem,
            "op": i,
            "name": name,
            "input": text(data),
            "weights": text(w),
            "output": text(out),
            "stride": stride,
            "padding": padding,
            "act_min": act_min,
            "act_max": act_max,
            "input_scale": data_quant.Scale(0),
            "input_zero": data_zero,
            "output_scale": out_quant.Scale(0),
            "output_zero": out_zero,
            "weight_scales": weight_scales,
            "macs": int(macs),
            "largest_accumulator": largest,
        })
    return rows


rows = []
for path in sys.argv[1:]:
    part = count(path)
    print(f"{path}: {sum(r['macs'] for r in part)} MACs")
    rows += part

with open("results/opcount.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
