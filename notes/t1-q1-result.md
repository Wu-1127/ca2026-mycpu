# T1 Q1: measurements and comparison with the predictions

Predictions: [`notes/t1-q1.md`](t1-q1.md) (divider 55, commit `e939684`) and [`notes/t1-q1-second.md`](t1-q1-second.md) (divider 110, commit `6591948`), both pushed before the runs below.

## Commands

```
make -C ../software strings CONSOLE_UART=1 BUILD=../build/uart
make verilator UART_DIVIDER=55
make sim UART_DIVIDER=55  ELF=../build/uart/sw/mycpu/rv32i/strings.elf
make verilator UART_DIVIDER=110
make sim UART_DIVIDER=110 ELF=../build/uart/sw/mycpu/rv32i/strings.elf
```

## Results

| Run | `cycles` | `instret` | `cycles - instret` |
|---|---|---|---|
| SimCtrl console (README) | 33624 | 33624 | 0 |
| UART console, divider 55 | 135297 | 135297 | 0 |
| UART console, divider 110 | 252533 | 252533 | 0 |

## Did the core wait for the UART?

No, as predicted: `cycles = instret` in both UART runs, so no cycle passed without a retired instruction. `uart_putc` reads `STATUS` until `tx_ready` before it writes `TXDATA`, so the write always finds a free FIFO entry and the UART never holds it. The program does wait for the UART, but in software.

## Where the extra instructions come from

The UART run at divider 55 retires 135297 - 33624 = 101673 more instructions than the SimCtrl run:
- each of the 232 characters costs 12 more instructions on the fast path (16 for `platform_putchar` + `uart_putc` with one pass of the loop, against 4 for the SimCtrl `platform_putchar`): 12 x 232 = 2784;
- the remaining 98889 instructions are passes of the polling loop at `0x8000133c`-`0x80001354` (7 instructions each): about 14100 passes, spent waiting for a free FIFO entry.

## Second divider: prediction and measurement

| | Predicted | Measured | Difference |
|---|---|---|---|
| `cycles` (divider 110) | 258497 | 252533 | -5964 (-2.3 %) |
| `instret` (divider 110) | 258497 | 252533 | -5964 (-2.3 %) |
| `cycles - instret` | 0 | 0 | 0 |

The conclusion holds (no hardware wait), and the count is 2.3 % below the prediction.

The model assumed that 232 - 8 = 224 characters each wait one whole frame (10 x divider cycles), so going from 55 to 110 should add 224 x 10 x 55 = 123200 cycles. The measured increase is 252533 - 135297 = 117236 cycles, which is 117236 / 550 ≈ 213 frames: about 11 characters fewer than the model assumed are on the waiting path.

The reason is that the program is not UART-bound everywhere. In some stretches it computes for a long time before it prints the next character: the checksum, and the formatting of `snprintf` and `printf`, above all the 64-bit number `18446744073709551615`, whose digits RV32I can only get through the software division `__udivdi3`. During those stretches the UART keeps sending from its FIFO, so the characters printed right after them wait less than a whole frame. The linear model counts their full frame time, so it overestimates the increase.

## A program that writes `TXDATA` without reading `STATUS`

- `instret` drops a lot: there is no polling loop, so the count comes back close to the SimCtrl run plus a few instructions per character, and it no longer depends on the divider.
- `cycles` stays about the same, because the run is still limited by the UART, but now the core waits in hardware: a store to `TXDATA` while the FIFO is full is held by the UART, and those cycles retire nothing, so `cycles > instret`.
- Whether every character is printed depends on Exercise 1.6 and Exercise 1.7:
  - 1.6: `done = !access || dmem.resp.valid`, so a held store is not done, `commit` stays false and the PC does not move until the UART answers;
  - 1.7: `DataBus` must return the selected device's `resp.valid`. Before my fix it returned the core's own `req.valid`, so every store counted as answered at once; the core never waited, and a character written to a full FIFO was lost. `T1UartSpec` caught exactly this ("0 cycles without a record").