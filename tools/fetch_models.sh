#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Download the MLPerf Tiny models at a pinned revision and check their SHA-256.
set -euo pipefail

REV=4addd0fa08d216e20637637874e084895f289da4
BASE=https://raw.githubusercontent.com/mlcommons/tiny/$REV/benchmark/training
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT=$ROOT/build/models

fetch() { # <path below BASE> <sha256>
    local file sum
    file=$OUT/$(basename "$1")
    [ -f "$file" ] || curl -fsSL -o "$file" "$BASE/$1"
    sum=$(shasum -a 256 "$file" | cut -d ' ' -f 1)
    if [ "$sum" != "$2" ]; then
        echo "FAIL $file: SHA-256 is $sum, expected $2" >&2
        rm -f "$file"
        exit 1
    fi
    echo "OK   $(basename "$file")"
}

mkdir -p "$OUT"
fetch anomaly_detection/trained_models/ad01_int8.tflite \
    87cf24194ef93d1d9b11a591d805526b98008e351655d29883c825c9c106ba24
fetch keyword_spotting/trained_models/kws_ref_model.tflite \
    aeea436800704fce17b17292e4412630ad856e9d777c044c64ef748a880bd0ae
fetch image_classification/trained_models/pretrainedResnet_quant.tflite \
    3c002613d1b2475eb51dd78dfb85a546c8ae658dee71cf6ade43b022fe205415