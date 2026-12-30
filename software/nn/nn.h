// SPDX-License-Identifier: MIT
// The layers of a quantized model, as tools/convert.py writes them.

#ifndef NN_H
#define NN_H

#include <stdint.h>

#define NN_TEST_INPUTS 4

enum nn_op {
    NN_FULLY_CONNECTED,
};

struct nn_layer {
    enum nn_op op;
    int in_len;   // elements of the input
    int out_len;  // elements of the output

    const int8_t *weights;       // [out_len][in_len]
    const int32_t *bias;         // one for each output, for the ref kernel
    const int32_t *folded_bias;  // bias - in_zero * (sum of the weights)

    // The scale is multiplier * 2^(shift - 31); shift is negative for a right
    // shift. A fully connected layer has one of each.
    const int32_t *multiplier;
    const int8_t *shift;

    int in_zero;   // the input value that means 0
    int out_zero;  // the output value that means 0
    int act_min;   // the range of the output
    int act_max;
};

struct nn_model {
    const char *name;
    int num_layers;
    const struct nn_layer *layers;
    const int *tensors;  // number of the golden tensor of each layer's output

    // The first golden inputs, the expected results, and the checksum of the
    // output of every layer: checksums[input * num_layers + layer].
    const int8_t *inputs;
    const int8_t *outputs;
    const uint32_t *checksums;
};

void nn_fully_connected(const struct nn_layer *l, const int8_t *x, int8_t *y);

#endif
