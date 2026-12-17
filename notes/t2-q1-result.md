# T2 Q1: measurements and comparison with the prediction

Prediction: [`notes/t2-q1.md`](t2-q1.md) (commit `8fbc555`), pushed before the runs below.
QR text (`T2.Q1.QR_TEXT`): `MYCPU P76141615 999`.

## Commands

```
make -C ../software qrcode ARCH=rv32im QR_TEXT='MYCPU P76141615 999' BUILD=../build/q1
make sim ELF=../build/q1/sw/mycpu/rv32im/qrcode.elf
make sim DIV_LATENCY=66 ELF=../build/q1/sw/mycpu/rv32im/qrcode.elf
make sim ELF=../build/q1/sw/mycpu/rv32im/qrcode.elf SIM_ARGS="+retire-log=q1.log"
```

## The four numbers (whole runs)

| Model | `cycles` | `instret` | `W = cycles - instret` |
|---|---|---|---|
| `DIV_LATENCY=34` | 3196871 | 2758339 | 438532 |
| `DIV_LATENCY=66` | 3609915 | 2758383 | 851532 |

## Cost of one division

A division is issued in cycle 0 and retires in the cycle of the response, cycle `latency`. Of its
`latency + 1` cycles, only the last retires, so a regular division adds `latency` cycles without a
record (34 or 66) and a special case adds 1 on both models. Check against `CoSimSpec`: 1752
instructions, 8568 = 34 x 252 and 16632 = 66 x 252 cycles for the divider.

## The computation

My prediction assumed the same number of divisions `N` on both models:
`W34 = 34 N + S`, `W66 = 66 N + S`, so `N = (W66 - W34) / 32`.
With the measured numbers this gives `N = 413000 / 32 = 12906.25` and `S = -280.5`, which is
impossible: the assumption does not hold, because `instret` differs by 44.

Allowing different counts, `W34 = 34 N34 + S` and `W66 = 66 N66 + S`:
- `438532 = 34 x 12898` and `851532 = 66 x 12902`: both divide exactly with `S = 0`.
- Any other `S` would have to be a multiple of both 34 and 66, i.e. of lcm(34, 66) = 1122. A QR
  encoder does not divide by zero a thousand times, so `S = 0`.
- Result: **12898 divisions on the 34-cycle model, 12902 on the 66-cycle model, none of them a
  special case.**

The wrong formula is off by exactly the 4 extra divisions: (66 x 12902 - 34 x 12898) / 32 =
12898 + 264 / 32 = 12906.25.

## Confirmation from the `+retire-log` (34-cycle model)

```
$ grep -cE "inst=0[23][0-9a-f]{2}[4-7c-f][0-9a-f][3b]3 " q1.log
12898
$ grep "^idle" q1.log | sort | uniq -c
12898 idle 34
```
The pattern matches funct7 = 0000001, funct3 >= 4 and opcode 0110011: every division instruction.
12898 divisions, each followed by exactly 34 idle cycles, and no `idle 1`: no special case.

## Does `instret` differ between the two models?

Yes: 2758383 on the 66-cycle model, 44 more. The program measures each of its ECC levels with
`CYCLE` and prints the count:

| Line | 34-cycle model | 66-cycle model | Digits |
|---|---|---|---|
| `perf: ecc=L cycles=` | 963904 | 1090016 | 6 -> 7 |
| `perf: ecc=M cycles=` | 946346 | 1063658 | 6 -> 7 |
| `perf: ecc=Q cycles=` | 1207225 | 1374105 | 7 -> 7 |

The slower model prints 2 more digits, 44 / 2 = 22 instructions per digit (the README gives the
same 22 for its own text), and 4 more divisions: each decimal digit takes one division and one
remainder by 10. Everything else is the same: the program's control flow does not depend on the
divider's latency, except through the numbers it prints about its own timing.

## Comparison with the prediction

- Cost per division (34 / 66, special case 1): as predicted.
- The formula with one `N` for both models: wrong, because the two runs do not execute the same
  number of divisions.
- `instret`: I predicted that it would differ only through UART polling; it differs, but because
  the printed cycle counts have more digits. The console of `qrcode` is SimCtrl, so there is no
  polling.
- First estimate of a few hundred divisions: far too low (12898).
- Special cases: 0, as predicted.