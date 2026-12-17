# T3 Q3: counters around my own code, measured

Prediction: [`notes/t3-q3.md`](t3-q3.md) (commit `8ae7397`), pushed before the runs below.

## The program

`software/programs/mywork`: a copy of `perf` whose `work()` is my own function, kept out of line
with `noinline` so that the measured code is one function in the disassembly:

```c
__attribute__((noinline)) static uint32_t work(void)
{
    uint32_t acc = 1;

    for (uint32_t i = 1; i <= 40; i++) {
        uint32_t d = (i % 7u) + 3u;
        acc = (acc * 1103515245u + 12345u) / d;
        data[i] = acc;
    }
    return acc;
}
```
`<work>` (`0x80000044`–`0x800000b0`): 10 instructions of setup, a loop of 17 instructions
(`0x8000006c`–`0x800000ac`, one `divu`; `i % 7` is computed with `mulhu` and shifts), and `ret`.
The measured window in `main`:
```
80000160: csrw mcountinhibit,a5   # release (a5 = 0)
80000164: jal  80000044 <work>
80000168: mv   a1,a0
8000016c: csrw mcountinhibit,s0   # freeze (s0 = 0x7fd)
```

```
make -C software mywork ARCH=rv32im_zicsr
make sim ELF=../build/sw/mycpu/rv32im_zicsr/mywork.elf
```

## Results

```
work: 1f346464
perf: mcycle 2054
perf: minstret 694
perf: event 1 (divider busy) 1360
perf: event 2 (taken branch or jump) 41
perf: event 3 (trap taken) 0
perf: event 4 (load-use stall) 0
perf: event 5 (flush bubble) 0
perf: event 6 (I-side wait) 0
perf: event 7 (D-side wait) 0
perf: event 8 (other) 0
partition: mcycle - minstret equals the sum of events 1, 4, 5, 6, 7, 8
```

- **Partition identity:** `mcycle - minstret` = 2054 - 694 = 1360 = event 1 + events 4 to 8
  (1360 + 0 + 0 + 0 + 0 + 0): every cycle without a retired instruction is a cycle of a division,
  40 divisions x 34 cycles.
- **`minstret`:** `jal` (1) + `<work>` (10 + 17 x 40 + 1 = 691) + `mv` (1) + the freezing `csrw`
  (1) = 694. The releasing `csrw` is not counted: `mcountinhibit` was still all ones before it. The
  freezing one is: it was 0 before it. The bit that decides is the one before the cycle.
- **Event 2:** 41, as predicted from the disassembly: `jal work` (1), the loop's `bne` taken 39 of
  its 40 times (1 x 39), and `ret` (1). No other branch or jump retires in the window.
- `taken branches counted: no` is `perf`'s own check (more than 64 for its `work()`); my function
  has 41.

## The final `csrw mcountinhibit` one instruction later

With `__asm__ volatile("nop");` before the final `CSRW(mcountinhibit, INHIBIT_ALL);`:
```
80000168: mv   a1,a0
8000016c: nop
80000170: csrw mcountinhibit,s0
```

| Counter | Before | With `nop` | Change |
|---|---|---|---|
| `mcycle` | 2054 | 2055 | +1 |
| `minstret` | 694 | 695 | +1 |
| Event 1 | 1360 | 1360 | 0 |
| Event 2 | 41 | 41 | 0 |
| Events 3 to 8 | 0 | 0 | 0 |

The `nop` is now inside the window: it takes one cycle and retires, so `mcycle` and `minstret` both
count it. It is not a branch or a jump (event 2), does not wait for the divider (event 1), and no
other event happens in its cycle, so the partition identity still holds (2055 - 695 = 1360).

## Comparison with the prediction

Every predicted value matched: event 2 = 41, divider busy = 1360, and +1 for `mcycle` and
`minstret` (0 for every event) when the freeze moves one instruction later. `minstret` (694),
which I did not predict, confirms the rule for the two `csrw mcountinhibit`.