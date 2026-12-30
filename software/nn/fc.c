// SPDX-License-Identifier: MIT
// The fully connected layer.

#include "nn.h"

// The direct loop nest, with the original bias.
void nn_fully_connected(const struct nn_layer *l, const int8_t *x, int8_t *y)
{
    int right = 31 - l->shift[0];

    for (int o = 0; o < l->out_len; o++) {
        const int8_t *w = l->weights + o * l->in_len;  // weights of output o
        int32_t acc = l->bias[o];

        // add w[i] * (x[i] - in_zero) to acc, for each input i
        for (int i = 0; i < l->in_len; i++) {
            acc += w[i] * (x[i] - l->in_zero);
        }

        // result = (acc * multiplier + half) >> right, in 64 bits
        int32_t result = 0;
        result =
            ((int64_t) acc * l->multiplier[0] + (1LL << (right - 1))) >> right;

        // add out_zero to result
        result += l->out_zero;

        // limit result to act_min .. act_max
        if (result > l->act_max) {
            result = l->act_max;
        } else if (result < l->act_min) {
            result = l->act_min;
        }

        y[o] = (int8_t) result;
    }
}
