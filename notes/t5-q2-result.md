# T5 Q2 Result: `duremark` with `RAM_WAIT=4` (`Forward+w4`, `rv32im_zicsr`)

## 1. Prediction vs. Measurement

In `q2.csv`, the `variant` column is recorded as `Forward+w4`, confirming that `RAM_WAIT=4` was active.

| Event | `RAM_WAIT=0` | Prediction | Measured `RAM_WAIT=4` | Meas. − Pred. |
|---|---:|---:|---:|---:|
| `hpm_instret` | 921,147 | 921,147 | 921,147 | 0 |
| `hpm1` (divider) | 0 | 0 | 0 | 0 |
| `hpm2` (taken branch/jump) | 142,033 | 142,033 | 142,033 | 0 |
| `hpm4` (load-use stall) | 59,183 | 59,183 | 59,183 | 0 |
| `hpm5` (flush bubble) | 284,066 | 284,066 | 284,066 | 0 |
| `hpm6` (I-side wait) | 142,033 | 3,826,621 | 2,521,329 | −1,305,292 |
| `hpm7` (D-side wait) | 330,135 | 1,650,675 | 1,650,675 | 0 |
| `hpm8` (other) | 52 | 52 | 0 | −52 |
| **`hpm_cycles`** | **1,736,616** | **6,741,744** | **5,436,400** | **−1,305,344** |
| **`hpm CPI`** | **1.885** | **7.319** | **5.902** | **−1.417** |

Partition check on measured `RAM_WAIT=4`:
`921,147 + 0 + 59,183 + 284,066 + 2,521,329 + 1,650,675 + 0 = 5,436,400`.

## 2. Explanation of Changes (Event by Event)

### `hpm7` (Exact Match: `1,650,675`)

Every load (`256,236`) and store (`73,899`) waited the full 5 cycles (`1 + RAM_WAIT=4`) for its RAM response (`330,135 × 5 = 1,650,675`, `+1,320,540` cycles over `RAM_WAIT=0`).

### `hpm6` (`−1,305,292` vs. Linear Prediction)

- **Observed fact**: `hpm6` grew by `+2,379,296` cycles instead of the linear estimate `+3,684,588`, a reduction of `1,305,292` cycles. This is very close to the `+1,320,540` extra wait cycles added to `hpm7`, leaving a gap of `1,320,540 − 1,305,292 = 15,248` cycles.
- **Hypothesis (not yet verified with waveforms)**: Under the partition priority (`hpm7 > hpm6 > hpm1 > hpm4 > hpm5 > hpm8`), whenever a D-side access stalls the pipeline in `MEM` waiting for its `RAM_WAIT=4` response (`hpm7`), the fetch unit is waiting for its own RAM response in the background during the same cycles. Because those cycles are counted in `hpm7`, the overlapping I-side waits are absorbed and do not increment `hpm6`.
- **Direction of the `15,248`-cycle gap**:
  - **Wrong-path fetches** on redirects cause total fetch requests to exceed `hpm_instret`, which pushes `hpm6` **higher** (making the reduction smaller than `1,320,540`).
  - **Non-overlapping D-side waits** (where the fetch unit is not waiting during a cycle of `hpm7`) mean fewer I-side wait cycles get absorbed, which also makes the reduction in `hpm6` **smaller** than `1,320,540`.

### `hpm4` (`59,183`, unchanged) and `hpm5` (`284,066`, unchanged)

Unlike `Stall` in Q1—where distance-2 `hpm4` stalls were absorbed by a middle memory access's `hpm7` wait—`Forward` has **no distance-2 `hpm4` stalls** to absorb (consistent with Q1 Section 4). Even though `RAM_WAIT=4` stretches every D-side wait to 5 cycles, the remaining distance-1 load-use stalls (`hpm4 = 59,183`) and the 2 flush bubbles per redirect (`hpm5 = 2 × 142,033 = 284,066`) are not absorbed by `hpm7`, so both counters remain completely unchanged.

### `hpm8` (`52` -> `0`, `−52` vs. Prediction)

- **Observed fact**: `hpm8` dropped from `52` at `RAM_WAIT=0` to `0` at `RAM_WAIT=4`.
- **Hypothesis (not yet verified with waveforms)**: `hpm8` is the lowest-priority bucket (filling the pipeline, serialization, and other remaining bubbles). When `RAM_WAIT=4` stretches every fetch and D-side access by 4 cycles, those 52 cycles are likely masked by higher-priority I-side (`hpm6`) or D-side (`hpm7`) waits occurring in the same cycles, so `hpm8` drops to `0`.

## 3. Command Line and Waveform

- **Command executed**:
  ```bash
  make bench-one VARIANT=Forward ARCH=rv32im_zicsr RAM_WAIT=4 BENCH_OUT=../build/q2.csv
  ```
  Waveform: The fetch/load waveform is in the T5 HackMD note.