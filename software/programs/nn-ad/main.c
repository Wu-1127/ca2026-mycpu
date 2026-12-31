// SPDX-License-Identifier: MIT
// Anomaly detection: run the model on the first golden inputs, measure every
// layer, and check the output of every layer against the golden checksum.
//
// Class privileged: the benchmark markers read the machine-mode counters.

#include <mmio.h>
#include <stdint.h>
#include <stdio.h>

#include "checksum.h"
#include "models/ad01_int8.h"

#define LENGTH 640  // elements of the input, and of the longest output

#ifndef NN_INPUTS
#define NN_INPUTS NN_TEST_INPUTS
#endif

static int8_t buffers[2][LENGTH] __attribute__((aligned(4)));

int main(void)
{
    const struct nn_model *m = &ad01_int8;
    int errors = 0;

    for (int n = 0; n < NN_INPUTS; n++) {
        int8_t *x = buffers[0], *y = buffers[1];
        uint32_t sum = 0;

        for (int i = 0; i < LENGTH; i++)
            x[i] = m->inputs[n * LENGTH + i];

        for (int k = 0; k < m->num_layers; k++) {
            const struct nn_layer *l = &m->layers[k];
            uint32_t want = m->checksums[n * m->num_layers + k];

            printf("perf: input %d layer %d\n", n, k);
            bench_mark_start();
            nn_fully_connected(l, x, y);
            bench_mark_stop();

            sum = nn_checksum(y, l->out_len);
            if (sum != want) {
                printf("FAIL input %d layer %d: checksum %08x, expected %08x\n",
                       n, k, (unsigned) sum, (unsigned) want);
                errors++;
            }

            // The output is the input of the next layer.
            int8_t *t = x;
            x = y;
            y = t;
        }
        printf("input %d: checksum %08x\n", n, (unsigned) sum);
    }
    printf("%s: %s\n", m->name, errors ? "FAIL" : "PASS");
    return errors != 0;
}
