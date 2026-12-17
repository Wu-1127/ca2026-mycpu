# T3 Q2: the tick divisor, measured

Prediction: [`notes/t3-q2.md`](t3-q2.md) (commit `aea8efb`), pushed before any run with my
`TICK_DIVISOR` (`T3.Q2.TICK_DIVISOR` = 5).

## Commands

```
make sim ELF=../build/sw/mycpu/rv32im_zicsr/irqtrap.elf SIM_ARGS="+retire-log=q2base.log"
make verilator TICK_DIVISOR=5
make sim TICK_DIVISOR=5 ELF=../build/sw/mycpu/rv32im_zicsr/irqtrap.elf SIM_ARGS="+retire-log=q2t5.log"
make sim TICK_DIVISOR=5 ELF=../build/sw/mycpu/rv32im_zicsr/perf.elf
make sim ELF=../build/sw/mycpu/rv32im_zicsr/perf.elf
make cosim-programs TICK_DIVISOR=5
```

## Measurements

| `irqtrap` | `TICK_DIVISOR = 1` | `TICK_DIVISOR = 5` | Difference |
|---|---|---|---|
| `cycles` | 35528 | 64233 | +28705 |
| `instret` | 31550 | 48261 | +16711 |
| `cycles - instret` | 3978 | 15972 | +11994 |
| WFI waits (`idle`) | 1485, 1465 | 7482, 7462 | +11994 |
| Interrupts (cycle) | 1555, 3094, 4633, 6172, 7711, 9250, 30479, 32017 | 7555, 15090, 22625, 30160, 37695, 45230, 53187, 60722 | |
| Ticks in the checksum | 6 of 8 | 3 of 8 | |

With `TICK_DIVISOR = 5`, consecutive interrupts are 7535 cycles apart: 1500 ticks x 5 cycles,
plus 35 cycles from the interrupt to the handler's read of `mtime`.

## 1. Prediction vs. actual

| Metric | Predicted | Actual | Notes |
|---|---|---|---|
| Total `cycles` | about 65000 (64000–66000) | 64233 | within 1.2 % |
| First 6 interrupts | 7555, 15094, 22633, 30172, 37711, 45250 | 7555, 15090, 22625, 30160, 37695, 45230 | spacing 7535, not 7539 |
| WFI wake-ups | about 53000 / 60500 | 53187 / 60722 | same 7535 spacing |
| WFI waits | 7485 / 7465 | 7482 / 7462 | 3 cycles off each |
| Ticks in `checksum` | 3 | 3 of 8 | the next 3 land in `while (ticks < 6);` |

## 2. Which output lines change, and why

**`irqtrap`** (`diff` of the two runs, without the command line):
```
< perf: 6 of 8 ticks landed in the checksum
< cycles=35528 instret=31550
---
> perf: 3 of 8 ticks landed in the checksum
> cycles=64233 instret=48261
```
- Unchanged: `checksum: 88080046`, `ticks: 6`, `wfi: 2 more ticks, woken at least twice`,
  `mie: 00000000, mip.MTIP: 1, bad causes: 0`. They check what the program computes and what the
  handler saw, which does not depend on when the ticks come, as long as the handler saves and
  restores the registers, counts every tick and WFI wakes on a pending and enabled interrupt.
  They are `expected.txt`, so `make test-programs` still passes.
- Changed: the `perf:` line and the harness's counts, both timing: a period is now 7500 cycles, so
  `checksum` ends after 3 ticks, and the busy wait and both WFIs are longer.

**`perf`**: identical (apart from the harness's note that the prediction was pushed). It reads
the counters and never enables a timer interrupt, so the speed of `mtime` changes nothing.

## 3. The increase of `cycles`

64233 − 35528 = 28705 = **11994** (longer WFI waits) + **16711** (more instructions).

- WFI: (7482 + 7462) − (1485 + 1465) = 14944 − 2950 = 11994; each wait is about 4 x 1500 = 6000
  cycles longer.
- Instructions: 48261 − 31550 = 16711. With `TICK_DIVISOR = 1` the 6th tick came at cycle 9250,
  inside `checksum`, so `while (ticks < 6);` ended at once. With 5, `checksum` ends after 3 ticks
  and the program polls `ticks` until the 6th, at cycle 45230; every polling cycle retires an
  instruction, so `cycles` and `instret` grow by the same 16711.
- Check: `cycles - instret` = 15972 = 30 x 34 (divisions in `printf`) + 7482 + 7462 (WFI) + 8
  (traps).

## 4. Why `make cosim-programs TICK_DIVISOR=5` still agrees

```
[info] PASS ecall: 4753 records in 4889 cycles (136 without a record) agree with the golden model, exit 0
[info] PASS perf: 12846 records in 17028 cycles (4182 without a record) agree with the golden model, exit 0
[info] PASS irqtrap: 48269 records in 64233 cycles (15964 without a record) agree with the golden model, exit 0
```
Co-simulation compares the architectural effect of each record, not the cycle in which it
happens. The golden model does not simulate time and does not know `TICK_DIVISOR`: what depends on
time it takes from the hardware's records. The `mip` of each record tells it when MTIP is pending,
so it takes the interrupt at the same instruction boundary, and the values that loads from the
CLINT's `mtime` return (in the handler's `mtime()`) are sampled from the records too. What it checks
is what the program determines from those inputs: registers, stores and the trap fields. With any
tick divisor, all 48269 records of `irqtrap` (48261 instructions and 8 traps) agree.