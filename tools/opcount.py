#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""List the operators of a model."""
import sys

import tflite

buf = open(sys.argv[1], "rb").read()
model = tflite.Model.GetRootAsModel(buf, 0)
graph = model.Subgraphs(0)

# for i in range(graph.OperatorsLength()):
#     op = graph.Operators(i)
#     print(f"op {i}:")
#     for n in op.InputsAsNumpy():
#         t = graph.Tensors(int(n))
#         print(f"  input tensor {n}: shape {t.ShapeAsNumpy()}")

# total = 0
# for i in range(graph.OperatorsLength()):
#     op = graph.Operators(i)
#     inputs = op.InputsAsNumpy()
#     weights = graph.Tensors(int(inputs[1]))
#     shape = weights.ShapeAsNumpy()
#     macs = shape[0] * shape[1]
#     total = total + macs
#     print(f"op {i}: weights {shape}, MACs {macs}")

# print(f"total: {total}")

names = {v: k for k, v in vars(tflite.BuiltinOperator).items() if isinstance(v, int)}

total = 0
for i in range(graph.OperatorsLength()):
    op = graph.Operators(i)
    code = model.OperatorCodes(op.OpcodeIndex()).BuiltinCode()
    name = names[code]
    inputs = op.InputsAsNumpy()
    outputs = op.OutputsAsNumpy()
    out = graph.Tensors(int(outputs[0])).ShapeAsNumpy()

    if name == "FULLY_CONNECTED":
        w = graph.Tensors(int(inputs[1])).ShapeAsNumpy()
        macs = w[0] * w[1]
    elif name in ("CONV_2D", "DEPTHWISE_CONV_2D"):
        w = graph.Tensors(int(inputs[1])).ShapeAsNumpy()
        macs = w[0] * w[1] * w[2] * w[3] * out[1] * out[2]
    else:
        macs = 0

    total = total + macs
    print(f"op {i}: {name}, output {out}, MACs {macs}")

print(f"total: {total}")