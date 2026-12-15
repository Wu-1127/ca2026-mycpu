# T1 Q2: measurement and comparison with the prediction

Prediction: [`notes/t1-q2.md`](t1-q2.md) (commit `ffcfea0`), pushed before the run below.

## Command and result

```
make verilator RAM_BYTES=1048576
make sim RAM_BYTES=1048576 ELF=../build/sw/mycpu/rv32i/quicksort.elf SIM_ARGS=+retire-log=q2.log
```
```
sim: halted: cause=5 (bad-address) pc=0x80000194 cycles=820 instret=819
make: *** [sim] Error 69
```

| | Predicted | Measured |
|---|---|---|
| Outcome | fault | halted |
| Instruction | `sw s1, 20(sp)` at `0x80000194` | `inst=00912a23` (`sw s1, 20(sp)`) at `pc=0x80000194` |
| Address | `0x803ffff4` | `0x803fffe0 + 20 = 0x803ffff4` (from the log, below) |
| Halt cause | `BadAddress` | `cause=5 (bad-address)` |
| Exit code | 69 | 69 |

Every item of the prediction holds.

## Explanation from the `+retire-log`

The last records of `q2.log`:
```
pc=80000038 inst=158000ef next=80000190 rd=1 val=8000003c mem=- csr=- trap=- halt=0 mip=-
pc=80000190 inst=fe010113 next=80000194 rd=2 val=803fffe0 mem=- csr=- trap=- halt=0 mip=-
pc=80000194 inst=00912a23 next=80000194 rd=0 val=00000000 mem=- csr=- trap=- halt=5 mip=-
idle 1
end cycles=820 instret=819 halt=5
```
- `0x80000038` is the `call main` of `crt0.S` (`jal ra`, `ra = 0x8000003c`).
- `0x80000190` is the first instruction of `main`, `addi sp, sp, -32`: `sp` becomes `0x803fffe0`.
- `0x80000194`, `sw s1, 20(sp)`, is the last record. It stores to `0x803fffe0 + 20 = 0x803ffff4`. Its record is that of an instruction that halts the core: `next = pc`, no register written (`rd=0`), no memory access (`mem=-`), and `halt=5`.

Where the address comes from: `software/runtime/link.ld` hard-wires the RAM to 4 MiB (`LENGTH = 4M`), so `__stack_top = 0x80000000 + 4 MiB = 0x80400000`, and `crt0.S` starts with `la sp, __stack_top`. With a 1 MiB RAM (`0x80000000` to `0x800fffff`), the stack lies outside the RAM. Everything below `_end = 0x80002550` (code, data, bss) is inside it, so the program runs until `main` first touches its stack frame (`platform_init` is a single `ret` on T1).

The path to the exit code: `0x803ffff4` is in no device's window, so `DataBus` takes its unmapped branch and answers at once with `error = true`; `MemoryAccess` reports `fault`; `CPU` finds no earlier cause and halts in the memory stage with `BadAddress` (Exercise 1.9); the store writes nothing, and the harness exits with 64 + 5 = 69. 819 instructions complete; the halting `sw` is the 820th cycle and changes no state, so it is not counted in `instret`.

## The smallest change outside the RTL

`software/Makefile` sets `LDFLAGS := ... -T runtime/link.ld` and has no variable for the RAM size, so the smallest change is one character of `link.ld`:
```diff
-    RAM (rwx) : ORIGIN = 0x80000000, LENGTH = 4M
+    RAM (rwx) : ORIGIN = 0x80000000, LENGTH = 1M
```
The stack then starts at `__stack_top = 0x80100000`, the top of the 1 MiB RAM, and `__heap_end = 0x800f0000` still lies above `_end`, so the `ASSERT` of `link.ld` holds.

```
make -C ../software quicksort BUILD=../build/ram1m
make sim RAM_BYTES=1048576 ELF=../build/ram1m/sw/mycpu/rv32i/quicksort.elf
```
```
n=200 min=-8376441 max=8366059
sorted=1 checksum=0xbbb77bac
cycles=31237 instret=31237
```
The program runs to the end with the same output and the same counts as on the 4 MiB RAM. I built it into its own directory and restored `link.ld` afterwards (the `+` after `head=` in the harness's stamp shows that the tree was modified for this run), because the linker script is shared by every program and task.