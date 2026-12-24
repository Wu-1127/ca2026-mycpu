# T5 Q3 Result: RAM Store vs. `SIMCTRL_PUTC` Store

## 1. Prediction vs. Measurement (`Forward`, `RAM_WAIT=0`)

- **Variant**: `Forward` (default of `make sim`; omitted in `notes/t5-q3.md`).
- Both loops execute 11 instructions per iteration and stabilize immediately after the first iteration (0 idle before iteration 1; 3 idle cycles at the loop head on every subsequent iteration from the taken `bnez` redirect).

| Metric | Predicted RAM | Measured RAM | Predicted `PUTC` | Measured `PUTC` | Delta (`PUTC` − RAM) |
|---|---:|---:|---:|---:|---:|
| Idle before `sw` | 1 | 1 | 2 | 2 | +1 |
| Cycles per store | 2 | 2 | 3 | 3 | +1 |
| Cycles per iteration (steady state) | — | 15 | — | 16 | +1 |

- **Iteration cycle breakdown**:
  - RAM loop: `11` (instructions) + `3` (loop-head redirect idle) + `1` (`sw` idle) = **`15` cycles/iter**
  - `PUTC` loop: `11` (instructions) + `3` (loop-head redirect idle) + `2` (`sw` idle) = **`16` cycles/iter**
- **Isolation check**: The `nop` immediately after `sw` has `idle = 0` in both loops, confirming that all extra wait cycles belong to the store itself and do not spill onto following instructions.

## 2. Why `PUTC` Costs +1 Cycle Over RAM

### Measured Total vs. Prediction

The measured **total cycle count** matches `notes/t5-q3.md`: `PUTC` takes **3 cycles per store** (`2` idle cycles), which is **+1 cycle** slower than a RAM store (`2` cycles per store, `1` idle cycle).

### Clarifying the Register Count (`+1`, Not `+2`) — Hypothesis

*Note: `notes/t5-q3.md` Section 3 listed both `MemPortSlave`'s AW/W `Queue` and the registered `b_valid` as `+1 cycle`, which could sound like `+2` over RAM. The retire log only proves the `+1` total difference, not which stage adds it; the breakdown below is a hypothesis and has not yet been verified with waveforms.*

- **Why the gap is `+1` rather than `+2`**: On the baseline RAM path (`Axi4LiteRam`), the Q1 waveform showed that `B` also returns **1 cycle after** the `AW`/`W` handshake completes. Because **both** paths pay 1 cycle for the registered `B` response (`Axi4LiteRam`'s response stage vs. `MemPortSlave`'s `b_valid` `RegInit`), those two 1-cycle stages cancel out in the comparison.
- **Extra stage on `PUTC`**: The **+1 cycle** that `PUTC` pays over RAM is hypothesized to come from **`MemPortSlave`'s AW/W `Queue`** (which latches `AW` and `W` before driving `write_ready` into `SimCtrl`), since `Axi4LiteRam` has no such queue in front of it, while the 5.2 arbiter (`w_free` high, uncontended) and `SimCtrl` itself (`req.ready := true.B`, `resp.valid := req.valid`) add 0 cycles.


## 3. Command Lines, Helper Script, and Waveform

Run the simulation commands inside the `5-soc/` directory (so `$PWD/../build/...` points to the repo-root `build/` directory):

- **Retire-log measurement**:
  ```bash
  cd 5-soc
  make sim ELF=$PWD/../build/sw/mycpu/rv32im_zicsr/store-ram-vs-putc.elf \
    SIM_ARGS="+retire-log=$HOME/ca-logs/t5/q3-retire.log"
  ```
- **Helper script**: `q3loop.py` accumulates cycles from the retire log, prints the idle cycles before each `sw` and the instruction immediately following it, and reports the cycles per iteration for both loops.
- **Per-cycle VALID/READY**: The per-cycle VALID/READY table of one device store is in the HackMD note.