# Source regression: rv32-dot4-pipeline

- Date: 2026-12-29
- Source: `amosjebastin-j/rv32-dot4-pipeline` at `c12a56a`
- Local change: removed `-g2005` from the `Makefile`
- Tools: Verilator 5.054, cocotb 2.1.0, Python 3.12.10

## Clean runs

```sh
make SIM=verilator EXTRA_ARGS=-Wno-fatal SEED=<1..10> NUM_PROGS=30
```

| Seed | Tests passed | Retired | Coverage |
|---|---|---|---|
| 1 | 7/7 | 9,509 | 95/95 |
| 2 | 7/7 | 9,779 | 95/95 |
| 3 | 7/7 | 9,544 | 95/95 |
| 4 | 7/7 | 9,756 | 95/95 |
| 5 | 7/7 | 9,655 | 95/95 |
| 6 | 7/7 | 9,721 | 95/95 |
| 7 | 7/7 | 9,726 | 95/95 |
| 8 | 7/7 | 9,682 | 95/95 |
| 9 | 7/7 | 9,925 | 95/95 |
| 10 | 7/7 | 9,980 | 95/95 |
| Total | | 97,277 | |

## Injected bugs

```sh
make SIM=verilator clean
make SIM=verilator EXTRA_ARGS=-Wno-fatal SEED=1 NUM_PROGS=10 DEFINES=BUG_<name>
```

| Bug | Tests failed | First lockstep mismatch | Expected | Got |
|---|---|---|---|---|
| `BUG_FWD_WB` | 5 of 7 | `sw`, `mem_wdata` | `0x88aa5a51` | `0x00000000` |
| `BUG_LOADUSE` | 4 of 7 | `sw`, `mem_wdata` | `0x88aa5a51` | `0x00000000` |
| `BUG_FLUSH` | 4 of 7 | `beq`, `pc` | `0x00000020` | `0x0000001c` |
| `BUG_X0` | 4 of 7 | `addi`, `rd_wdata` | `0x00000000` | `0x00000005` |
| `BUG_SRA` | 3 of 7 | `sra`, `rd_wdata` | `0xffffffff` | `0x7fffffff` |
| `BUG_LH_ZEXT` | 3 of 7 | `lh`, `rd_wdata` | `0xffffaabb` | `0x0000aabb` |
| `BUG_DOT4_SIGN` | 3 of 7 | `dot4`, `rd_wdata` | `0xffffff75` | `0x00000075` |