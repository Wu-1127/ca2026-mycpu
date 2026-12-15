# Task 1 Q1 — Second Divider Prediction (`divider = 110`)

## 1. Baseline & First Measurement (`divider = 55`)
- **SimCtrl baseline (`strings.elf`)**: `instret = 33,624`
- **UART measurement (`divider = 55`)**: `cycles = 135,297`, `instret = 135,297`
- **Total characters printed**: $N = 232$ bytes (TX FIFO depth = 8 bytes; last 8 bytes stay in FIFO when `EXIT` is written, so $232 - 8 = 224$ characters are bottlenecked by UART transmission).

## 2. Linear UART-Bound Model
When UART transmission time per byte ($10 \times \text{divider}$ cycles for 1 start + 8 data + 1 stop bit) exceeds the CPU's per-character processing time (~145 instructions + `uart_putc` overhead), the core enters the `STATUS` polling loop on every byte after the initial 8-byte FIFO burst:

$$\text{cycles}(\text{divider}) = (N - 8) \times 10 \times \text{divider} + C_{\text{base}}$$

From `divider = 55`:
- UART-bound transfer cycles: $224 \times 10 \times 55 = 123,200$
- Non-stalled execution overhead: $C_{\text{base}} = 135,297 - 123,200 = 12,097\text{ cycles}$

*(Note: `divider = 16` gives $10 \times 16 = 160\text{ cycles/byte}$, which sits right at the crossover boundary with the CPU's per-character loop cost and therefore does not lie cleanly in the linear UART-bound regime. Choosing `divider = 110` keeps the workload firmly UART-bound.)*

## 3. Prediction for `divider = 110`
- $\Delta\text{cycles} = 224 \times 10 \times (110 - 55) = 123,200$
- **Predicted `cycles`**: $135,297 + 123,200 = \mathbf{258,497}$
- **Predicted `instret`**: $\mathbf{258,497}$ (strictly equal to `cycles`, because all waiting occurs in software polling loops where every cycle retires an instruction with zero hardware stalls).