// SPDX-License-Identifier: MIT
// The fully connected layer.

#include "nn.h"

// Scale the sum with one rounding, in 64 bits, and limit it to the output
// range.
static int8_t scale_once(const struct nn_layer *l, int32_t acc)
{
    int right = 31 - l->shift[0];
    int32_t result =
        ((int64_t) acc * l->multiplier[0] + (1LL << (right - 1))) >> right;

    result += l->out_zero;
    if (result > l->act_max)
        result = l->act_max;
    else if (result < l->act_min)
        result = l->act_min;
    return (int8_t) result;
}

#ifdef NN_KERNEL_ref

// The direct loop nest, with the original bias.
void nn_fully_connected(const struct nn_layer *l, const int8_t *x, int8_t *y)
{
    for (int o = 0; o < l->out_len; o++) {
        const int8_t *w = l->weights + o * l->in_len;
        int32_t acc = l->bias[o];

        for (int i = 0; i < l->in_len; i++)
            acc += w[i] * (x[i] - l->in_zero);
        y[o] = scale_once(l, acc);
    }
}

#else

// Return acc + the sum of w[i] * x[i], for i = 0 to n - 1.
static int32_t dot(const int8_t *w, const int8_t *x, int n, int32_t acc)
{
    // 16 elements in each iteration, to take fewer branches.
    while (n >= 16) {
        acc += w[0] * x[0];
        acc += w[1] * x[1];
        acc += w[2] * x[2];
        acc += w[3] * x[3];
        acc += w[4] * x[4];
        acc += w[5] * x[5];
        acc += w[6] * x[6];
        acc += w[7] * x[7];
        acc += w[8] * x[8];
        acc += w[9] * x[9];
        acc += w[10] * x[10];
        acc += w[11] * x[11];
        acc += w[12] * x[12];
        acc += w[13] * x[13];
        acc += w[14] * x[14];
        acc += w[15] * x[15];

        w += 16;
        x += 16;
        n -= 16;
    }

    for (int i = 0; i < n; i++) {
        acc += w[i] * x[i];
    }

    return acc;
}

// The folded bias holds the zero point, so the loop uses the inputs directly.
void nn_fully_connected(const struct nn_layer *l, const int8_t *x, int8_t *y)
{
    for (int o = 0; o < l->out_len; o++) {
        const int8_t *w = l->weights + o * l->in_len;
        int32_t acc = dot(w, x, l->in_len, l->folded_bias[o]);

        y[o] = scale_once(l, acc);
    }
}

#endif
