# T4 Q1 Result: Dhrystone with I_WAIT=3, D_WAIT=3 (EarlyBranch)

Prediction commit: `6ac8a0d236` (`notes/t4-q1.md`, unchanged).

## Prediction vs. Measurement

| Metric | Baseline (0 wait) | Predicted | Measured | Diff |
| :--- | ---: | ---: | ---: | ---: |
| `cycles` | 321,538 | >= 741,574 | 681,054 | ~ -60,520 |
| `instret` | 243,020 | 243,020 | 243,020 | 0 |
| `CPI` | 1.323 | ~ 3.05 | 2.802 | -0.248 |
| `hpm4` (load-use) | 35,000 | 35,000 | 35,000 | 0 |
| `hpm5` (flush bubble) | 43,509 | 43,509 | 23,009 | -20,500 |
| `hpm6` (I-side wait) | 0 | >= 130,527 | 90,527 | -40,000 |
| `hpm7` (D-side wait) | 0 | 289,509 | 289,509 | 0 (exact) |
| `hpm8` (other) | 32 | 32 | 28 | -4 |

Partition check (inclusive of measurement boundary):
`681114 - 243041 = 438073 = 35000 + 23009 + 90527 + 289509 + 28`

### CPI Breakdown
CPI increased from `1.323` to `2.802` (`+1.479`):
- `hpm7` (D-side wait): `289509 / 243020 = +1.191`
- `hpm6` (I-side wait): `90527 / 243020 = +0.373`
- `hpm5` (flush bubble reduction): `-20500 / 243020 = -0.084`
- Sum: `+1.191 + 0.373 - 0.084 = +1.480` (matches `+1.479` within rounding)

## 1. Why Did `hpm5` Drop from 43,509 to 23,009?

After a redirect, fetch needs `1 + 3` cycles to deliver the target instruction to ID. If an older load or store (ahead of the branch) enters MEM and waits for 3 cycles during that window, the entire pipeline stalls.

Because `id_issue` requires `ex_free`, ID never emits a bubble while the pipeline is stalled. While the memory access in MEM finishes, fetch works in the background and covers all or part of the `1 + 3` cycle latency. Therefore, for those **20,500** redirects, the flush bubble was **never generated at all**, and the I-side wait was completely or partially hidden (rather than being generated and reclassified).

## 2. Why Is `hpm6` 40,000 Lower Than `43509 * 3` (130,527)?

For the same reason: while the pipeline is stalled on a D-side wait in MEM, fetch continues waiting in the background. When the memory access completes, part or all of the 3-cycle fetch latency has already elapsed, so those cycles are never emitted as `InstructionWait` (`event 6`) bubbles.

Notice the numerical relationship:
```
hpm6 = 90,527 = 23,009 * 3 + 21,500
```
- `23,009 * 3 = 69,027` accounts for the 23,009 redirects whose flush bubbles were not absorbed by a D-side stall (each paying the full 3-cycle fetch wait).
- The remaining `21,500` happens to equal `20,500 + 1,000`. As a **speculation** (not a proven conclusion): the `20,500` could come from each of the 20,500 hidden redirects still exposing 1 cycle of fetch wait after the D-side stall clears, while the extra `1,000` could be tied to the loop count (note that `hpm4 = 35,000 = 35 * 1,000`, consistent with 1,000 iterations).

## 3. Is `fetchDepth = 4` Enough in Practice?

In theory, steady-state straight-line code at `I_WAIT = 3` needs `depth >= I_WAIT + 2 = 5`, so `fetchDepth = 4` can only sustain 4 instructions every 5 cycles.

However, on Dhrystone, the aggregate `hpm6` counter **cannot** separate extra waits caused by `fetchDepth = 4` from unhidden redirect fetch waits:
- The fact that measured `hpm6` (`90,527`) is below `43,509 * 3` (`130,527`) does **not** prove the depth limit caused zero penalty, because any depth-cap waits that did occur would be mixed into the remaining `21,500` cycles (or hidden behind D-side stalls).
- To isolate whether `fetchDepth = 4` actually costs extra cycles on Dhrystone, we would need to compare against a run with `fetchDepth >= 5` (or instrument depth-cap stalls separately).

## 4. What Assumption Was Missed in the Prediction?

The prediction assumed that I-side waits, D-side waits, and flush bubbles add up independently, only noting briefly that I-side and D-side waits might slightly overlap.

It missed how T4's counter rules interact with pipeline stalls (`data_wait` and `counted()` in `CPU.scala:521-523`):
- A cycle is counted as D-side wait (`event 7`) whenever MEM holds an instruction waiting on data memory.
- Other events (such as `FlushBubble` and `InstructionWait`) are only counted when a bubble actually reaches MEM.
- The key mechanism is not priority-based reclassification, but that **no bubbles enter MEM while the pipeline is stalled on a D-side wait**—allowing fetch to finish in the background and eliminating `20,500` flush bubbles and `40,000` I-side wait cycles from ever being charged.