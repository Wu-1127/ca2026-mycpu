# T2 Q2: measurements and comparison with the prediction

Prediction: [`notes/t2-q2.md`](t2-q2.md) (commit `abed68b`), pushed before the runs below.
`LOOPS` (`T2.Q2.LOOPS`): 1000. Both builds run on the 34-cycle model.

## Commands

```
make -C software dhrystone LOOPS=1000 ARCH=rv32i  BUILD=../build/q2
make -C software dhrystone LOOPS=1000 ARCH=rv32im BUILD=../build/q2
cd 2-rv32im
make sim ELF=../build/q2/sw/mycpu/rv32i/dhrystone.elf  SIM_ARGS="+retire-log=q2i.log"
make sim ELF=../build/q2/sw/mycpu/rv32im/dhrystone.elf SIM_ARGS="+retire-log=q2m.log"
```

## Results

| Build | `perf: cycles` | `perf: instret` | harness `cycles` | harness `instret` |
|---|---|---|---|---|
| `rv32i` | 489083 | 489082 | 521551 | 521551 |
| `rv32im` | 486083 | 486082 | 515271 | 513707 |
| difference | -3000 | -3000 | -6280 | -7844 |

## Why hardware M changes `perf: cycles` so little

The measured window is Dhrystone's main loop, and no function of the loop divides: in the `rv32i`
disassembly the only callers of `__udivsi3`, `__umodsi3` and `__udivdi3` are `format` (inside
`printf`) and `MycpuReport`, which run after the window, when the results are printed.

The 3000 cycles (3 per loop) do not come from a division, and not from `__mulsi3` either, as I
predicted: in the `rv32i` build only `__udivdi3` and `format` call `__mulsi3`. They come from
`Proc_8`, the only loop function in which the `rv32im` build has a `mul`. It indexes the
two-dimensional array with a row of 51 x 4 = 204 bytes:

| Build | multiplication by 204 | `Proc8` |
|---|---|---|
| `rv32im` | `li a6,204; mul a6,a4,a6` (2) | 25 instructions |
| `rv32i` | `slli; add; slli; add; slli` (5: 3x, 51x, 204x) | 28 instructions |

`Proc_8` runs once per loop, and `mul` answers in the cycle of the instruction, so the loop is 3
cycles shorter: 3 x 1000 = 3000.

Outside the window the `rv32im` run divides 46 times: `cycles - instret` = 1564 = 34 x 46, every
division a regular one. The whole run saves only 6280 cycles (1.2 %), 3280 of them outside the
loop: the program spends about 94 % of its cycles in the loop (486083 / 515271), and only
prints a few numbers after it.

## One division, and the libgcc call that computes the same thing

In the `rv32im` log the divisions after the loop come in pairs, `remu a5,a0,s3` at `80001288` and
`divu a0,a0,s3` at `800012a0`, with `s3 = 10`:

```
511242:pc=80001288 inst=033577b3 ... rd=15 val=00000003
511249:pc=800012a0 inst=03355533 ... rd=10 val=0000bde0
```

48608 x 10 + 3 = 486083: the program prints its own `perf: cycles` digit by digit, with one
`remu` and one `divu` per digit (as in Q1). Each takes 35 cycles (1 to issue, 34 to wait).

The `rv32i` run prints its own count, 489083, with `__umodsi3` and `__udivsi3`. Recording `a0`
and `a1` at the entry of `__udivsi3` (`80002278`) and counting records up to its `ret`
(`800022bc`):

```
2 158 0007767a 0000000a
2 158 0007767b 0000000a
```

489083 / 10 retires 158 instructions in the core of `__udivsi3` alone (plus the caller's `jal`
and the wrapper of `__umodsi3`), against 35 cycles for `divu` or `remu`.

## When libgcc is faster

All 94 calls of `__udivsi3` in the `rv32i` run, by length:

| Length | Dividend / divisor | Quotient | k |
|---|---|---|---|
| 12 | 0..7 / 10, 477 / 64000, 1085 / 61135 | 0 | 0 |
| 14 | 10 / 10 | 1 | 0 |
| 22 | 11, 17, 18 / 10 | 1 | 1 |
| 38, 40 | 48, 65, 66 / 10 | 4..6 | 3 |
| 64 | 489 / 10 | 48 | 6 |
| 96 | 4890 / 10 | 489 | 9 |
| 128 | 48908 / 10 | 4890 | 13 |
| 158 | 489083 / 10 | 48908 | 16 |

`k` is the number of left shifts of the alignment loop (until `divisor << k >= dividend`); the
second loop then runs `k + 1` times. The length is about `12 + 9 k`, inside the 8 to 11 per step
of my prediction.

- **A pair for which libgcc is faster:** 5 / 10 (quotient 0): 12 instructions, or 17 / 10
  (quotient 1): 22 instructions, against 35 cycles for the divider.
- **The property that decides it:** not the size of the operands but the length of the quotient,
  i.e. how far apart their most significant bits are. With quotient 0 or 1 libgcc is clearly
  faster; at k = 2 (quotient 2 or 3) the core plus the call overhead is about 30 + 1..5, even with
  the divider (no such call in this run, an estimate from the slope); from quotient 4 (k = 3) on,
  the divider is faster, and 489083 / 10 costs libgcc 4.5 times as much.

Not followed further: the `rv32i` run calls `__udivsi3` 94 times, the `rv32im` run executes 46
divisions, because `__udivdi3` (64-bit) calls `__udivsi3` and `__umodsi3` several times on `rv32i`
and is built from `divu` and `remu` on `rv32im`.

## Comparison with the prediction

- Divisions only outside the measured window: as predicted.
- `perf: cycles` nearly the same: as predicted, but the difference of 3000 comes from the
  compiler's `mul` for the array index in `Proc_8`, not from `__mulsi3`.
- Harness `cycles` "significantly lower": wrong; only 1.2 %, because the program divides 46 times
  and spends 94 % of its time in the loop.
- Cost formula and deciding property (MSB distance, small quotient): as predicted, slope about 9.