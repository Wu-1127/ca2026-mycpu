# T4 Q3 Result: `csrr-minstret` (Serialization & `Other` Events)

Prediction note: `notes/t4-q3.md` (10 iterations, 9 taken branches, 12 instructions per iteration).

## Overall Simulation Totals

| Variant | `cycles` | `instret` |
| :--- | ---: | ---: |
| **Stall** | 578 | 306 |
| **Forward** | 506 | 306 |
| **EarlyBranch** | 457 | 306 |

## Prediction vs. Measurement (Steady-State Iteration)

| Variant | Before `csrr` (`0x74`) | Before `add` (`0x78`) | After taken `bnez` (`0x60`) | Cycles / iter | CPI (Pred / Meas) | Match? |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: |
| **Stall** | `idle 2` × 10 | `idle 2` × 10 | `idle 2` × 9 | `12 + 2 + 2 + 2 = 18` | `1.500` / `1.500` | Match |
| **Forward** | `idle 2` × 10 | `idle 2` × 10 | `idle 2` × 9 | `12 + 2 + 2 + 2 = 18` | `1.500` / `1.500` | Match |
| **EarlyBranch** | `idle 2` × 10 | `idle 2` × 10 | `idle 1` × 9 | `12 + 2 + 2 + 1 = 17` | `1.417` / `1.417` | Match |

## `awk` Idle Counts

```text
== Stall
before csrr: idle 2 x 10
before add: idle 2 x 10
before addi: idle 2 x 9
== Forward
before csrr: idle 2 x 10
before add: idle 2 x 10
before addi: idle 2 x 9
== EarlyBranch
before csrr: idle 2 x 10
before add: idle 2 x 10
before addi: idle 1 x 9
```

## Retire Log Excerpt (One Complete Iteration)

### Stall (`q3-Stall.log`, lines 56–70 — 18 cycles)
```text
idle 2
pc=80000060 inst=fffe8e93 next=80000064 rd=29 val=00000008 mem=- csr=- trap=- halt=0 mip=-
pc=80000064 inst=00000013 next=80000068 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000068 inst=00000013 next=8000006c rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=8000006c inst=00000013 next=80000070 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000070 inst=00000013 next=80000074 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=80000074 inst=b02022f3 next=80000078 rd=5 val=0000002c mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=80000078 inst=00528f33 next=8000007c rd=30 val=00000058 mem=- csr=- trap=- halt=0 mip=-
pc=8000007c inst=00000013 next=80000080 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000080 inst=00000013 next=80000084 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000084 inst=00000013 next=80000088 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000088 inst=00000013 next=8000008c rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=8000008c inst=fc0e9ae3 next=80000060 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
```

### EarlyBranch (`q3-EarlyBranch.log`, lines 51–65 — 17 cycles)
```text
idle 1
pc=80000060 inst=fffe8e93 next=80000064 rd=29 val=00000008 mem=- csr=- trap=- halt=0 mip=-
pc=80000064 inst=00000013 next=80000068 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000068 inst=00000013 next=8000006c rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=8000006c inst=00000013 next=80000070 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000070 inst=00000013 next=80000074 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=80000074 inst=b02022f3 next=80000078 rd=5 val=0000002c mem=- csr=- trap=- halt=0 mip=-
idle 2
pc=80000078 inst=00528f33 next=8000007c rd=30 val=00000058 mem=- csr=- trap=- halt=0 mip=-
pc=8000007c inst=00000013 next=80000080 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000080 inst=00000013 next=80000084 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000084 inst=00000013 next=80000088 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=80000088 inst=00000013 next=8000008c rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
pc=8000008c inst=fc0e9ae3 next=80000060 rd=0 val=00000000 mem=- csr=- trap=- halt=0 mip=-
```

## Observations

- **`minstret` advances by 12 per iteration**: Across three consecutive iterations in `q3-Stall.log`, `csrr t0, minstret` reads `0x20`, `0x2c`, and `0x38` (each step is `0x0c = 12`), matching the 12 instructions in the loop body and confirming that serialization ensures all older instructions have committed and no younger instructions have committed.
- **No extra wait after `csrr` commits**: `add t5, t0, t0` (`0x80000078`) writes `0x58 = 2 × 0x2c`, showing it receives the exact `t0` value directly through MEM/WB or the register file as soon as it leaves ID.
- **Only difference between variants is the branch flush cycle**: Stall and EarlyBranch show identical `idle 2` before `csrr` (`serial_wait`) and `idle 2` before `add` (`behind_serial`); the only difference inside the loop is `idle 2` vs. `idle 1` before `0x80000060` (`addi`).
- **4 `Other` cycles per `csrr` (event 8)**: 2 cycles before `csrr` (`serial_wait`) and 2 cycles after (`behind_serial`). Although `HazardUnit` asserts `hazard.io.stall` for `add`, `behind_serial` is also true on those cycles, so `id_bubble` charges them to `Other` rather than `LoadUseStall`.

## Conclusion

The measurements match the prediction note completely, with no discrepancies to explain.
