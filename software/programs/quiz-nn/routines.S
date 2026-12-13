// SPDX-License-Identifier: MIT
// quiz-nn: write the routines of Problem E of the quiz here, in RV32I assembly.
// The contracts are in quiz-nn.h; the checks in main.c say what each routine
// must compute, and `make -C <task> quiz` prints what it costs.
//
// Rules: base RV32I only (no M, no CSR, no ecall: scripts/quiz-check.py reads this
// object file); a0 and a1 carry the arguments and the results; s0 to s11 and sp
// must come back as they were; a routine may call another one of this file.
// quiz_states (the array of states) is defined by main.c: use
// lui/addi with %hi(quiz_states) and %lo(quiz_states). The tables of the network
// come in through the pointer in a1 of quiz_net.
// Every routine below returns zeros, so every check fails until you replace it.

    .text

    .globl quiz_rank
    .type quiz_rank, @function
quiz_rank:                      # a0 = p * 1197 + o, p = a0, o = a1
    slli t0, a0, 1
    add t0, t0, a0
    slli a0, a0, 4
    add a0, a0, t0
    slli t0, a0, 6
    sub a0, t0, a0
    add a0, a0, a1
    ret
    .size quiz_rank, .-quiz_rank

    .globl quiz_slot
    .type quiz_slot, @function
quiz_slot:                      # a0 = quiz_states + 130 * i, i = a0
    slli t1, a0, 7
    slli a0, a0, 1
    add a0, a0, t1
    lui t0, %hi(quiz_states)
    addi t0, t0, %lo(quiz_states)
    add a0, t0, a0
    ret
    .size quiz_slot, .-quiz_slot

    .globl quiz_state_copy
    .type quiz_state_copy, @function
quiz_state_copy:                # element dst = element src, dst = a0, src = a1 (even)
    beq a0, a1, 2f

    lui t0, %hi(quiz_states)
    addi t0, t0, %lo(quiz_states)

    slli t1, a0, 7
    slli a0, a0, 1
    add a0, a0, t1
    add a0, t0, a0

    slli t1, a1, 7
    slli a1, a1, 1
    add a1, a1, t1
    add a1, t0, a1

    li t2, 2
1:
    lw t0, 0(a1)
    sw t0, 0(a0)
    lw t0, 4(a1)
    sw t0, 4(a0)
    lw t0, 8(a1)
    sw t0, 8(a0)
    lw t0, 12(a1)
    sw t0, 12(a0)
    lw t0, 16(a1)
    sw t0, 16(a0)
    lw t0, 20(a1)
    sw t0, 20(a0)
    lw t0, 24(a1)
    sw t0, 24(a0)
    lw t0, 28(a1)
    sw t0, 28(a0)
    lw t0, 32(a1)
    sw t0, 32(a0)
    lw t0, 36(a1)
    sw t0, 36(a0)
    lw t0, 40(a1)
    sw t0, 40(a0)
    lw t0, 44(a1)
    sw t0, 44(a0)
    lw t0, 48(a1)
    sw t0, 48(a0)
    lw t0, 52(a1)
    sw t0, 52(a0)
    lw t0, 56(a1)
    sw t0, 56(a0)
    lw t0, 60(a1)
    sw t0, 60(a0)

    addi a1, a1, 64
    addi a0, a0, 64
    addi t2, t2, -1
    bnez t2, 1b

    lhu t0, 0(a1)
    sh t0, 0(a0)
2:
    ret
    .size quiz_state_copy, .-quiz_state_copy

    .globl quiz_mul16
    .type quiz_mul16, @function
quiz_mul16:                     # a0 = a * b, a = a0, b = a1 from -4096 to 4096
    mv t2, a1
    bgez a1, 1f
    neg a1, a1
1:
    mv t0, a0
    li a0, 0
    beqz a1, 4f
2:
    andi t1, a1, 1
    beqz t1, 3f
    add a0, a0, t0
3:
    slli t0, t0, 1
    srli a1, a1, 1
    bnez a1, 2b
    bgez t2, 4f
    neg a0, a0
4:
    ret
    .size quiz_mul16, .-quiz_mul16

    .globl quiz_net
    .type quiz_net, @function
quiz_net:                       # a0 = the sine of u in Q4.12, u = a0, tables at a1
    addi sp, sp, -32
    sw ra, 28(sp)
    sw s0, 24(sp)
    sw s1, 20(sp)
    sw s2, 16(sp)
    sw s3, 12(sp)
    sw s4, 8(sp)
    sw s5, 4(sp)

    mv s0, a1
    mv s1, a1
    mv s2, a0
    lh s3, 48(s0)
    slli s3, s3, 12
    addi s4, s0, 16
1:
    lh a0, 0(s1)
    mv a1, s2
    call quiz_mul16
    srai a0, a0, 12
    lh t0, 16(s1)
    add a0, a0, t0

    li t0, 16384
    add t0, a0, t0
    bgez t0, 2f
    li t0, 0
2:
    li t1, 32767
    bge t1, t0, 3f
    mv t0, t1
3:
    srli t1, t0, 10
    andi a1, t0, 1023

    slli t1, t1, 1
    add t1, s0, t1
    lh s5, 50(t1)
    lh t2, 52(t1)
    sub a0, t2, s5

    call quiz_mul16
    srai a0, a0, 10
    add a1, s5, a0

    lh a0, 32(s1)
    call quiz_mul16
    add s3, s3, a0

    addi s1, s1, 2
    bne s1, s4, 1b

    srai a0, s3, 12

    lw s5, 4(sp)
    lw s4, 8(sp)
    lw s3, 12(sp)
    lw s2, 16(sp)
    lw s1, 20(sp)
    lw s0, 24(sp)
    lw ra, 28(sp)
    addi sp, sp, 32
    ret
    .size quiz_net, .-quiz_net

    .globl quiz_dfs
    .type quiz_dfs, @function
quiz_dfs:                       # a0 = sum over m = n..0 of (x ^ m), n = a0, x = a1
    beqz a0, 1f
    addi sp, sp, -16
    sw ra, 12(sp)
    sw s0, 8(sp)
    xor s0, a1, a0
    addi a0, a0, -1
    call quiz_dfs
    add a0, a0, s0
    lw s0, 8(sp)
    lw ra, 12(sp)
    addi sp, sp, 16
    ret
1:
    mv a0, a1
    ret
    .size quiz_dfs, .-quiz_dfs
