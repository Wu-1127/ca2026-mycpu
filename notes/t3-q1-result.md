# T3 Q1: where the timer lands, measured

Prediction: [`notes/t3-q1.md`](t3-q1.md) (commit `1da0cf4`), pushed before the run below.

## The program

`software/programs/irqdiv`: a copy of `irqtrap` with `PERIOD = 1373` and a division in the loop of
`checksum`: `x / d` with `d = i % 7 + 3` (3 to 9, never 0, so no special case). With `-O2`
`checksum` is inlined into `main`; its loop is `0x80000234`–`0x80000278`, 18 instructions with
one `divu` at `0x80000270` (`i % 7` is computed with `mulh` and shifts, not with `rem`).

```
make -C software irqdiv ARCH=rv32im_zicsr
make sim ELF=../build/sw/mycpu/rv32im_zicsr/irqdiv.elf SIM_ARGS="+retire-log=q1.log"
```
```
checksum: 05b63545
ticks: 6
wfi: 2 more ticks, woken at least twice
mie: 00000000, mip.MTIP: 1, bad causes: 0
perf: 6 of 8 ticks landed in the checksum
cycles=164300 instret=58547
```

## Three interrupts

With `TICK_DIVISOR = 1`, `mtime` is the cycle number, and an enabled interrupt is taken in the cycle
in which `mip.MTIP` rises (latency 0): the cycle of the interrupt is the `mtimecmp` the program wrote.
Cycle numbers are counted from the retire log (one per record, plus the `idle` lines).

| Interrupt | `mtimecmp` written | Cycle | Log line | Record | Preempted instruction |
|---|---|---|---|---|---|
| 1st | `0x593` = 1427 (line 65) | 1427 | 574 | `pc=80000270 inst=00000000 next=80000044 trap=80000007:00000000` | `divu` (after `idle 30`) |
| 2nd | `0xb17` = 2839 (line 623) | 2839 | 1128 | `pc=8000024c inst=00000000 next=80000044 trap=80000007:00000000` | `add` |
| 3rd | `0x109b` = 4251 (line 1177) | 4251 | 1682 | `pc=80000270 inst=00000000 next=80000044 trap=80000007:00000000` | `divu` (after `idle 34`) |

The interrupts come every 1412 cycles: `PERIOD` (1373) plus the 39 cycles from the interrupt to the
handler's read of `mtime`, to which it adds `PERIOD`. In the `checksum` they landed on `divu` and
`add` in turn (observed: cycles 1427, 4251, 7075 on `divu`; 2839, 5663, 8487 on `add`). The last two
interrupts (cycles 159379 and 160790) wake the program from its WFIs.

## An interrupt on a division in progress

```
pc=8000026c ... add                          cycle 1396
idle 30                                      divu issued in cycle 1397, 30 cycles of stall
pc=80000270 ... trap=80000007:00000000       cycle 1427: the interrupt; the division is killed
...
pc=800000d0 inst=30200073 next=80000270      mret
idle 34
pc=80000270 inst=02f657b3 ...                the divu again, from the start
```
- **Lost:** 30 cycles of the division (the interrupt cycle itself is the trap's).
- **After the `mret`:** the division starts again from the beginning: 34 cycles of stall and the
  cycle of its response, 35 in all.

The 3rd and 5th interrupts landed after `idle 34`: the division had waited its full 34 cycles and
would have answered in the cycle of the interrupt, but the interrupt wins over its completion, so
all 34 cycles were lost and the division ran again after the `mret`.

## `cycles - instret`, event by event

```
$ grep "^idle" q1.log | sort | uniq -c | sort -rn
3030 idle 34
   1 idle 30
   1 idle 1357
   1 idle 1338
$ grep -cE "inst=0[23][0-9a-f]{2}[4-7c-f][0-9a-f][3b]3 " q1.log
3028
```

| Event | Calculation | Cycles |
|---|---|---|
| Completed divisions (3000 in `checksum`, 28 in `printf`) | 3028 x 34 | 102952 |
| Interrupted divisions (lost) | 30 + 34 + 34 | 98 |
| WFI waits | 1357 + 1338 | 2695 |
| Traps (8 timer interrupts, 1 cycle each) | 8 x 1 | 8 |
| **Total** | | **105753** = 164300 - 58547 |

The 3030 `idle 34` lines are the 3028 completed divisions and the 2 divisions killed after a full wait.

## Comparison with the prediction

- Loop cost (18 instructions, 52 cycles per iteration), all 6 interrupts inside `checksum`, the
  restart of 35 cycles after `mret`, and 8 trap cycles: as predicted.
- Interrupts on a division: predicted about 4 (6 x 34/52, treating them as random); measured 3. The
  interrupts are not random: they come every 1412 cycles, and in this run they hit `divu` and `add`
  in turn.
- Cycles lost on interrupted divisions: predicted about 66 (an average of 16.5); measured 98, because
  two of the three hits came in the last cycle of a division and lost all 34 cycles.
- Divisions: predicted 3000; measured 3028, the other 28 in `printf`.