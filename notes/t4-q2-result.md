# T4 Q2 Result: `load-nop-store` (`lw; nop; sw`)

Prediction note: `notes/t4-q2.md` (10 iterations, 9 taken branches).

## Overall Simulation Totals

| Variant | `cycles` | `instret` |
| :--- | ---: | ---: |
| **Stall** | 584 | 328 |
| **Forward** | 495 | 328 |
| **EarlyBranch** | 444 | 328 |

## Prediction vs. Measurement

| Variant | `idle` before `0x8000008c` (`sw`) | `idle` before `0x80000070` (`addi`) | Match? |
| :--- | :--- | :--- | :--- |
| **Stall** | Predicted: `1` (10 times) / Measured: `1` (10 times) | Predicted: `2` (9 times, iters 2–10) / Measured: `2` (9 times, iters 2–10) | Match |
| **Forward** | Predicted: `0` / Measured: `0` | Predicted: `2` (9 times, iters 2–10) / Measured: `2` (9 times, iters 2–10) | Match |
| **EarlyBranch** | Predicted: `0` / Measured: `0` | Predicted: `1` (9 times, iters 2–10) / Measured: `1` (9 times, iters 2–10) | Match |

## `awk` Idle Counts

```text
== Stall
before sw: idle 1 x 10
before addi: idle 2 x 9
== Forward
before addi: idle 2 x 9
== EarlyBranch
before addi: idle 1 x 9
```

## Retire Log Excerpt (`Stall`, one loop iteration)

From the `lw` at `0x80000084` through the `bnez` at `0x800000a0` to the next iteration's `addi` at `0x80000070` (lines 68–78 of the log), showing `idle 1` before `sw` (`0x8000008c`) and `idle 2` before `addi` (`0x80000070`). The `lw` reads `0x80001cf0` (the address of `cell`) from `cell+8`, and the `sw` writes `7` to `cell+4` (`0x80001cf4`), so every access in the loop is a valid RAM access:

```text
pc=80000084 inst=0083a583 next=80000088 rd=11 val=80001cf0 mem=r:80001cf8:4:80001cf0 csr=- trap=- halt=0 mip=-
pc=80000088 inst=00000013 next=8000008c rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
idle 1
pc=8000008c inst=0065a223 next=80000090 rd=0 val=00000000 mem=w:80001cf4:4:00000007 csr=- trap=- halt=0 mip=-
pc=80000090 inst=00000013 next=80000094 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000094 inst=00000013 next=80000098 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000098 inst=00000013 next=8000009c rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=8000009c inst=00000013 next=800000a0 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=800000a0 inst=fc0e98e3 next=80000070 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=80000070 inst=fffe8e93 next=80000074 rd=29 val=00000007 mem=- csr=- trap=- halt=0 mip=-
```

## Waveform Note

The waveform screenshot of the stall cycles will be placed in the HackMD notes. This result file is a plain-text file tracked in git, so images are not stored here.
