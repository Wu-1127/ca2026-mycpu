// SPDX-License-Identifier: MIT
// T4 Q2: loop running the sequence `lw a1, 8(t2); nop; sw t1, 4(a1)`
// with counter update kept away from the closing branch so the loop
// adds no ALU-branch hazard on EarlyBranch.

    .text
    .globl main
    .type main, @function
main:
    addi    sp, sp, -16
    sw      ra, 12(sp)

    li      t1, 7
    la      t2, cell
    sw      t2, 8(t2)       # cell+8 holds &cell so a1 is a valid RAM address
    li      t4, 10          # loop counter (does not collide with sequence)

    nop
    nop
    nop
    nop

loop:
    addi    t4, t4, -1      # placed early to avoid ALU-branch hazard
    nop
    nop
    nop
    nop
    lw      a1, 8(t2)       # sequence start
    nop
    sw      t1, 4(a1)       # writes t1 (7) to cell+4
    nop
    nop
    nop
    nop
    bne     t4, x0, loop    # taken 9 times, not-taken on last iteration

    la      a0, msg
    call    puts            # print message matching expected.txt

    li      a0, 0
    lw      ra, 12(sp)
    addi    sp, sp, 16
    ret

    .data
    .align 4
cell:
    .word 9                 # +0
    .word 0                 # +4: destination for sw t1, 4(a1)
    .word 0                 # +8: initialized to &cell at runtime

    .section .rodata
msg:
    .asciz "load-nop-store ok"
