// SPDX-License-Identifier: MIT
// T4 Q3: loop executing `csrr t0, minstret` followed immediately by a consumer
// `add t5, t0, t0` to observe serialization (event 8) and why the consumer
// stall is charged to Other instead of LoadUseStall.

    .text
    .globl main
    .type main, @function
main:
    addi    sp, sp, -16
    sw      ra, 12(sp)

    li      t4, 10          # 10 iterations (9 taken branches)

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
    csrr    t0, minstret    # serializing instruction (T4.Q3.COUNTER)
    add     t5, t0, t0      # immediate consumer of csrr result
    nop
    nop
    nop
    nop
    bnez    t4, loop        # taken 9 times, not-taken on last iteration

    la      a0, msg
    call    puts

    li      a0, 0
    lw      ra, 12(sp)
    addi    sp, sp, 16
    ret

    .section .rodata
msg:
    .asciz "csrr-minstret ok"
