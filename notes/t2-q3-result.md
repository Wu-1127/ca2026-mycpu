# T2 Q3: one division under the microscope

Prediction: [`notes/t2-q3.md`](t2-q3.md) (commit `6d1f9c7`), pushed before the waveform below.

## The division

Division #5 of the Q1 run (QR text `MYCPU P76141615 999`, 34-cycle model): `rem` at
`pc = 0x8000076c`, 11 % 3. It is not the first one. Its cycle, from the `+retire-log` of the Q1 run
(the records and the `idle` lines before it): 263859.

## Commands

```
make sim ELF=../build/q1/sw/mycpu/rv32im/qrcode.elf SIM_ARGS="+retire-log=q1.log"
make sim ELF=../build/q1/sw/mycpu/rv32im/qrcode.elf SIM_ARGS="+trace=q3.fst +trace-start=263700"
make test-riscv-tests MUTANT=no-div-stall
```

A first run with `MAX_CYCLES=264000` to cut the trace short stopped with exit code 124 and left an
FST file with the signal names but no values, so the trace runs to the end of the program.

## The waveform

![start of the division](<screenshot URL>)
![end of the division](<screenshot URL>)

One cycle is 2 ps. The fire is at 535931 ps, and (535931 - 8213) / 2 = 263859, the cycle from the
retire log. A register shows a value written in one cycle from the next cycle on.

| Cycle | Time (ps) | `state` | `req_valid` / `req_ready` | `busy` | `resp_valid` | `done` / `completes` / `wen` | PC | `quotient` | `remainder` | `count` |
|---|---|---|---|---|---|---|---|---|---|---|
| t | 535931 | Idle | 1 / 1 (fire) | 0 | 0 | 0 / 0 / 0 | 8000076c | 0 | 96 | 0 |
| t+1 | 535933 | Setup | 1 / 0 | 1 | 0 | 0 / 0 / 0 | 8000076c | b | 96 | 0 |
| t+2 | 535935 | Iterate | 1 / 0 | 1 | 0 | 0 / 0 / 0 | 8000076c | b | 0 | 0 |
| t+3 | 535937 | Iterate | 1 / 0 | 1 | 0 | 0 / 0 / 0 | 8000076c | 16 | 0 | 1 |
| t+4 | 535939 | Iterate | 1 / 0 | 1 | 0 | 0 / 0 / 0 | 8000076c | 2c | 0 | 2 |
| ... | | Iterate | | 1 | 0 | 0 / 0 / 0 | 8000076c | | | |
| t+33 | 535997 | Iterate | 1 / 0 | 1 | 0 | 0 / 0 / 0 | 8000076c | 80000001 | 2 | 1f |
| t+34 | 535999 | Finish | 1 / 0 | 1 | **1** | **1 / 1 / 1** | 8000076c | 3 | 2 | 0 |
| t+35 | 536001 | Idle | 0 / 1 | 0 | 0 | 1 / 1 / 0 | **80000770** | 3 | 2 | 0 |

- The request is accepted in cycle t, the response comes in cycle t+34: a latency of 34.
- The PC stays at `0x8000076c` for 35 cycles, t to t+34, and the register file's write enable is low
  from t to t+33 and high once, in t+34, when `rem` writes 2.
- `remainder = 0x96` and `divisor = 0x441` before the setup cycle are left from division #4
  (150 / 1089); they are overwritten before they are read.
- At t+33, `quotient = 0x80000001` shows that it is a shift register: its top bit is the last bit
  of the dividend still to come down, its bottom bit the first quotient bit found.

## The two iterations by hand

11 = `0x0000000b`, 3 = `0x00000003`; both positive, so the setup cycle keeps them and
`negate_result = 0`.

| After | `shifted = Cat(remainder, quotient(31))` | fits (>= 3)? | `remainder` | `quotient` | Waveform |
|---|---|---|---|---|---|
| setup | – | – | 0 | `0x0000000b` | t+2: `b`, `0` ✓ |
| iteration 1 | 0 | no | 0 | `0x00000016` | t+3: `16`, `0` ✓ |
| iteration 2 | 0 | no | 0 | `0x0000002c` | t+4: `2c`, `0` ✓ |

The first quotient bits are 0 because the high bits of 11 are 0; the result after 32 iterations is
quotient 3, remainder 2 (11 = 3 x 3 + 2).

## If `completes` did not wait for the execute stage

`Execute` itself would still be right (its `done` waits for `resp.valid`), but the core would
complete the division in cycle t: `completes` and `wen` high at 535931 ps, the stale value of
`resp.bits` (what the divider's registers hold from an earlier request) written to `rd`, and the PC
at `0x80000770` in cycle t+1. `req_valid` would drop after one cycle; the divider would still run
to Finish and answer, but the core would no longer be there to take the answer.

Which spec fails first: not `T2ExecuteSpec`, which tests `Execute` alone and would pass, but the
specs of the whole core. In the order of `make test` the first is `RiscvTestsSpec`. The
`no-div-stall` mutant, which completes a division at once, shows it:

```
$ make test-riscv-tests MUTANT=no-div-stall
[info]   List("rv32um-div: instruction 3 (cycle 4):
[info]     core:  8000000c  02c5c733  div a4, a1, a2           a4 <- 0x00000000
[info]     model: 8000000c  02c5c733  div a4, a1, a2           a4 <- 0x00000003
...
[info]     core:  8000000c  02c5f733  remu a4, a1, a2          a4 <- 0x00000000
[info]     model: 8000000c  02c5f733  remu a4, a1, a2          a4 <- 0x00000002
```
`rv32um-div`, `divu`, `rem` and `remu` fail at their first division (20 / 6): the core writes 0
instead of 3 or 2. `T2CpuSpec` (`retire` in cycle 0 of 34) and `StallSpec` would fail in the same
way.

## Comparison with the prediction

- Cycles of the request and the response, the PC, the write enable, and the registers after the
  setup cycle and two iterations: all as predicted.
- The spec that fails first: I predicted `T2ExecuteSpec`, from the failures of Exercise 2.6. But
  2.6 broke `Execute`'s own `done`; a `completes` that ignores `done` leaves `Execute` correct, so
  only the core-level specs fail, `RiscvTestsSpec` first.