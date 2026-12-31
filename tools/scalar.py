#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Collect the cycles of every layer from the logs of the nn-* programs.

Usage: scalar.py <model>:<kernel>:<log> ... > results/scalar.csv

Only the first input of each log is used. The multiply-accumulates of a layer
come from results/opcount.csv.
"""
import csv
import re
import sys

EVENTS = ["divider_busy", "taken_branch", "trap_taken", "load_use_stall",
          "flush_bubble", "i_side_wait", "d_side_wait", "other"]
PARTITION = [0, 3, 4, 5, 6, 7]  # the events that share out the lost cycles
LAYER = re.compile(r"perf: input 0 layer (\d+)\n"
                   r"perf: hpm cycles=(\d+) instret=(\d+) events=([\d,]+)")

with open("results/opcount.csv") as f:
    macs = {(r["model"], int(r["op"])): int(r["macs"])
            for r in csv.DictReader(f)}

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["model", "kernel", "layer", "macs", "cycles", "instret",
                 *EVENTS, "cyc_per_mac"])
for argument in sys.argv[1:]:
    model, kernel, log = argument.split(":", 2)
    with open(log) as f:
        found = LAYER.findall(f.read())
    if not found:
        sys.exit(f"scalar: no layer in {log}")
    total = total_macs = 0
    for layer, cycles, instret, events in found:
        cycles, instret = int(cycles), int(instret)
        events = [int(e) for e in events.split(",")]
        if cycles - instret != sum(events[i] for i in PARTITION):
            sys.exit(f"scalar: {log}: layer {layer}: the events do not add up")
        n = macs[model, int(layer)]
        writer.writerow([model, kernel, layer, n, cycles, instret, *events,
                         f"{cycles / n:.2f}" if n else ""])
        total += cycles
        total_macs += n
    print(f"{model} {kernel}: {len(found)} layers, {total} cycles, "
          f"{total / total_macs:.2f} for each MAC", file=sys.stderr)
