# Task 1 Q3 — Dhrystone at two LOOPS values

## 1. Setup and results

Default hardware configuration (RAM 4 MiB, UART divider 16), `dhrystone.elf`
run with `LOOPS = 2000` and `LOOPS = 1400`:

| `LOOPS` | `perf: cycles` | `perf: instret` | printed `perf: cycles/loop` | whole-run cycles |
| :---: | :---: | :---: | :---: | :---: |
| 2000 | 978083 | 978082 | 489 | 1010815 |
| 1400 | 684683 | 684682 | 489 | 717335 |

Logs: `build/t1-q3-2000.log`, `build/t1-q3-1400.log`; retire log `q3-2000.log`.

## 2. Two-point subtraction

1. Cycles per loop:
   $(978083 - 684683) / (2000 - 1400) = 293400 / 600 = 489$.
2. Fixed cost inside the measured window but outside the loop:
   - `LOOPS = 2000`: $978083 - 2000 \times 489 = 83$
   - `LOOPS = 1400`: $684683 - 1400 \times 489 = 83$
   - So $\text{perf: cycles} = 489 \times \text{LOOPS} + 83$.
3. Comparison with the printed `perf: cycles/loop`:
   both are 489, but Dhrystone computes it as an integer division of the
   whole window ($978083 / 2000 = 489.04 \to 489$), so the 83 fixed cycles
   are spread over the loops and only disappear because the fraction is
   truncated. The two-point method separates the fixed cost and gives the
   pure per-loop cost.

## 3. Why `perf: cycles` is always `perf: instret + 1`

In both runs `perf: cycles - perf: instret = 1`, independent of `LOOPS`.
In the retire log, each 64-bit counter read is high, low, high
(`lw a0,0(a0)` at `pc=80000044`); `0x10001008` is the low half of CYCLE and
`0x10001010` the low half of INSTRET:

| Point | CYCLE read (low) | INSTRET read (low) | Records apart |
| :--- | :--- | :--- | :---: |
| Start | line 11053, `0x2b2b` = 11051 | line 11093, `0x2b53` = 11091 | 40 |
| End | line 989136, `0xf17ce` = 989134 | line 989175, `0xf17f5` = 989173 | 39 |

- $\text{perf: cycles} = 989134 - 11051 = 978083$
- $\text{perf: instret} = 989173 - 11091 = 978082$
- The single-cycle core retires one instruction per cycle, so records apart
  equals counter difference. The INSTRET window starts 40 cycles after the
  CYCLE window but ends only 39 cycles after it, so it is 1 shorter.

Instruction-level cause (diff of the pc sequences between the two reads):
35 instructions are identical (the shared read helper and call sequence).
The only difference is between saving the CYCLE value and calling the
INSTRET read:

- Start, `0x80000880`–`0x8000088c` (4): `mv s11,a0`; `sw a1,4(sp)`;
  `lui s5,0x80003`; `jal ra,0x800000c4`
- End, `0x8000095c`–`0x80000964` (3): `mv s0,a0`; `mv s2,a1`;
  `jal ra,0x800000c4`

Both save the two CYCLE halves with 2 instructions. At the start the
compiler scheduled one extra instruction, `lui s5,0x80003`, that prepares an
address for later code and has nothing to do with timing, between the two
reads. That single instruction is the constant difference of 1: it comes
from code scheduling, not from the hardware.