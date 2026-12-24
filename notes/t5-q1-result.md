# T5 Q1 Result: `qrcode-table-L` on `Stall` (`rv32im_zicsr`)

## 1. Prediction vs. Measurement

| Metric | T4 `Stall` | Predicted T5 | Measured T5 | Delta (Meas. − Pred.) |
|---|---:|---:|---:|---:|
| `hpm_instret` | 630,138 | 630,138 | 630,138 | 0 |
| `hpm1` (divider) | 92,174 | 92,174 | 92,174 | 0 |
| `hpm2` (taken branch/jump) | 83,410 | 83,410 | 83,410 | 0 |
| `hpm3` (traps) | 0 | 0 | 0 | 0 |
| `hpm4` (load-use / data hazard) | 390,408 | 390,408 | 386,424 | −3,984 |
| `hpm5` (flush bubble) | 166,820 | 166,820 | 166,820 | 0 |
| `hpm6` (I-side wait) | 0 | 83,410 | 83,410 | 0 |
| `hpm7` (D-side wait) | 0 | 130,082 | 130,082 | 0 |
| `hpm8` (other) | 34 | 34 | 34 | 0 |
| **`hpm_cycles`** | **1,279,574** | **1,493,066** | **1,489,082** | **−3,984** |

- Total extra idle cycles: `1,489,082 − 1,279,574 = 209,508`
- Difference from the linear (no-overlap) model: `1,489,082 − 1,493,066 = −3,984`
- Partition check on measured T5: `630,138 + 92,174 + 386,424 + 166,820 + 83,410 + 130,082 + 34 = 1,489,082`

## 2. Breakdown of the −3,984 Cycles

All −3,984 cycles come from six repeating loop sites:
`2,525 + 1,305 + 120 + 25 + 8 + 1 = 3,984`

| Group | Count | Site (`pc` / consumer) | Middle Inst (`prev`) | Producer (`prev2`) | T4 Idle (consumer) | T5 Idle (`prev` / consumer) |
|---|---:|---|---|---|---:|---|
| 1 | 2,525 | `80000a78` (`alu-imm`, `rd=13`) | `load` (`80000a74`) | `load` (`80000a70`, `rd=11`) | 1 | 1 / 0 |
| 2 | 1,305 | `80000844` (`branch`, `rd=0`) | `load` (`80000840`) | `alu-imm` (`8000083c`, `rd=17`) | 1 | 1 / 0 |
| 3 | 120 | `80000dd8` (`alu`, `rd=13`) | `load` (`80000dd4`) | `load` (`80000dd0`, `rd=13`) | 1 | 1 / 0 |
| 4 | 25 | `800002a4` (`alu`, `rd=29`) | `load` (`800002a0`) | `alu-imm` (`8000029c`, `rd=15`) | 1 | 1 / 0 |
| 5 | 8 | `800011f0` (`alu`, `rd=16`) | `store` (`800011ec`) | `alu` (`800011e8`, `rd=15`) | 1 | 1 / 0 |
| 6 | 1 | `80000e58` (`alu-imm`, `rd=28`) | `load` (`80000e54`) | `alu` (`80000e50`, `rd=28`) | 1 | 1 / 0 |
| **Total** | **3,984** | | | | | |

## 3. Why the −3,984 Cycles Disappear

### Evidence (Confirmed from Retire Logs)

All six repeating loop sites share the exact same structure in the retire logs:
- The consumer depends on `prev2` (distance 2), with a `load` or `store` (`prev`) in between.
- On T4 (`Stall`), the 1 idle cycle sits before the consumer (for example, in Group 2: `80000840` has `idle=0` and `80000844` has `idle=1`).
- On T5 (`Stall`), `prev` gains 1 idle cycle and the consumer's idle cycle drops to 0 (in Group 2: `80000840` has `idle=1` and `80000844` has `idle=0`).
- In short, the consumer's original 1-cycle `hpm4` stall is absorbed by the middle memory access's 1-cycle `hpm7` bus wait, so `hpm4` drops by exactly 3,984 while `hpm7` stays at 130,082.

### Hypothesis (Not Verified with Waveforms)

- *This part has not been checked against waveforms (`io_obs_pipe` / `loadUseStall`).*
- My hypothesis is that when `prev` (the middle `load`/`store`) stalls the pipeline in `MEM` waiting for its AXI4-Lite response (`hpm7`), the stall allows `prev2` to finish moving out of `MEM` / completing writeback before the pipeline resumes, so the consumer's original `hpm4` bubble either never gets injected or is dropped in favor of `hpm7` on the stall cycle.

## 4. Comparison with Another Variant: `Forward` (`rv32im_zicsr`, `qrcode-table-L`)

| Metric | T4 `Forward` | T5 `Forward` | Delta (T5 − T4) |
|---|---:|---:|---:|
| `hpm_cycles` | 932,500 | 1,145,992 | +213,492 |
| `hpm4` (load-use stall) | 43,334 | 43,334 | 0 |

On `Forward`, the measured delta (`+213,492`) matches the linear model (`96,262 loads + 33,820 stores + 83,410 redirects = 213,492`) with **zero overlap**: `hpm4` stays at `43,334` without any reduction. Unlike `Stall`, `Forward` has no distance-2 `hpm4` stalls for a middle `load`/`store` bus wait to absorb, and its remaining distance-1 load-use stalls did not overlap with `hpm7` in the measured run.

## 5. Parameters, Command Lines, and Scripts

- **Parameters**: benchmark `qrcode-table-L`, build `rv32im_zicsr`, primary variant `Stall`, comparison variant `Forward`.
- **Commands executed**:
  ```bash
  make -C 4-pipeline bench
  make -C 5-soc bench
  make -C 4-pipeline sim VARIANT=Stall ELF=build/sw/mycpu/rv32im_zicsr/qrcode.elf SIM_ARGS="+retire-log=q1-t4-retire.log"
  make -C 5-soc sim VARIANT=Stall ELF=build/sw/mycpu/rv32im_zicsr/qrcode.elf SIM_ARGS="+retire-log=q1-t5-retire.log"
  make -C 5-soc sim VARIANT=Forward ELF=build/sw/mycpu/rv32im_zicsr/qrcode.elf SIM_ARGS="+retire-log=q1-t5fwd-retire.log"
  ```
- **Helper scripts**:
  - `q1count.py`: parses the retire log using writes to `mcountinhibit` (`csr=320`) to isolate the `L` region, counts dynamic loads, stores, and redirects, and cross-checks the region boundaries against `hpm_instret` (`630,138`), `hpm2` (`83,410`), and total idle cycles (`649,436`) from `t4.csv`.
  - `q1diff.py`: aligns the T4 and T5 `L` regions instruction by instruction and flags every site whose idle-cycle delta deviates from the linear model (`load/store +1`, `redirect +1`), isolating the six repeating sites that sum to `−3,984`.
