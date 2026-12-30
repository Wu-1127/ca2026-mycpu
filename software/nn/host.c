// SPDX-License-Identifier: MIT
// Run a model on this computer and compare the output of every layer with the
// golden data, for every input. Run it from the top of the repository.

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "models/ad01_int8.h"
#include "nn.h"

#define MAX_TENSOR 8000
#define MAX_LAYERS 16

static FILE *open_golden(const char *model, int tensor)
{
    char path[256];
    snprintf(path, sizeof(path), "golden/%s/t%d.bin", model, tensor);
    FILE *f = fopen(path, "rb");
    if (!f) {
        fprintf(stderr, "cannot open %s (run tools/golden.py)\n", path);
        exit(2);
    }
    return f;
}

static int check(const struct nn_model *m)
{
    static int8_t x[MAX_TENSOR], y[MAX_TENSOR], want[MAX_TENSOR];
    FILE *golden[MAX_LAYERS];
    FILE *in = open_golden(m->name, 0);
    int inputs = 0;

    for (int k = 0; k < m->num_layers; k++)
        golden[k] = open_golden(m->name, m->tensors[k]);

    size_t in_len = (size_t) m->layers[0].in_len;
    while (fread(x, 1, in_len, in) == in_len) {
        for (int k = 0; k < m->num_layers; k++) {
            const struct nn_layer *l = &m->layers[k];
            size_t len = (size_t) l->out_len;

            nn_fully_connected(l, x, y);
            if (fread(want, 1, len, golden[k]) != len) {
                fprintf(stderr, "t%d.bin is too short\n", m->tensors[k]);
                exit(2);
            }
            for (size_t i = 0; i < len; i++) {
                if (y[i] != want[i]) {
                    printf(
                        "FAIL %s: input %d, layer %d (tensor %d), index %d: "
                        "got %d, expected %d\n",
                        m->name, inputs, k, m->tensors[k], (int) i, y[i],
                        want[i]);
                    return 1;
                }
            }
            memcpy(x, y, len);
        }
        inputs++;
    }
    printf("PASS %s: %d inputs, %d layers\n", m->name, inputs, m->num_layers);
    return inputs == 0;
}

int main(void)
{
    return check(&ad01_int8);
}
