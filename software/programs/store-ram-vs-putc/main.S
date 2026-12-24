// SPDX-License-Identifier: MIT
// T5 Q3: compare RAM store (cell) vs MMIO store (SIMCTRL_PUTC 0x10001004)
// Both loops run 10 iterations with nop padding to isolate each sw from
// loop-counter and branch hazards.

    .text
    .globl main
    .type main, @function
main:
    addi    sp, sp, -16
    sw      ra, 12(sp)

    li      t1, 0x41        # 'A' (written to both RAM cell and PUTC)
    la      t2, cell        # RAM target address
    li      t3, 0x10001004  # SIMCTRL_BASE + SIMCTRL_PUTC

    # Loop 1: 10 stores to RAM
    li      t4, 10
    nop
    nop
    nop
    nop
ram_loop:
    addi    t4, t4, -1
    nop
    nop
    nop
    nop
    sw      t1, 0(t2)       # store to RAM
    nop
    nop
    nop
    nop
    bne     t4, x0, ram_loop

    # Loop 2: 10 stores to SIMCTRL_PUTC (prints 10 'A's)
    li      t4, 10
    nop
    nop
    nop
    nop
putc_loop:
    addi    t4, t4, -1
    nop
    nop
    nop
    nop
    sw      t1, 0(t3)       # store to PUTC
    nop
    nop
    nop
    nop
    bne     t4, x0, putc_loop

    la      a0, msg
    call    puts

    li      a0, 0
    lw      ra, 12(sp)
    addi    sp, sp, 16
    ret

    .data
    .align 4
cell:
    .word 0

    .section .rodata
msg:
    .asciz " store-ram-vs-putc ok"
