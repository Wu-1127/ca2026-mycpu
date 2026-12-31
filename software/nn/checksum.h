// SPDX-License-Identifier: MIT
// The checksum of a layer's output, as tools/convert.py computes it.

#ifndef CHECKSUM_H
#define CHECKSUM_H

#include <stdint.h>

// 32-bit FNV-1a hash of n bytes.
static inline uint32_t nn_checksum(const int8_t *data, int n)
{
    uint32_t hash = 0x811c9dc5u;

    for (int i = 0; i < n; i++)
        hash = (hash ^ (uint8_t) data[i]) * 0x01000193u;
    return hash;
}

#endif
