#!/bin/sh
# Translates atek303_seq.nitro to C++ and compares it with the VCV generator.
# VCV_SRC points at UZZ-VCV-RACK/src (default: the sibling checkout in /mnt/SPEED/CODE).
set -e
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO=$(CDPATH= cd -- "$HERE/../../.." && pwd)
VCV_SRC=${VCV_SRC:-$REPO/../VCV-Rack/UZZ-VCV-RACK/src}
OUT=${TMPDIR:-/tmp}/atek303-seq-test
mkdir -p "$OUT"
python3 "$REPO/tools/nitro2cpp.py" "$HERE/../atek303_seq.nitro" "$OUT/seq.h"
c++ -std=c++17 -O2 -fwrapv -I "$OUT" -I "$VCV_SRC" "$HERE/compare_vcv.cc" -o "$OUT/compare_vcv"
"$OUT/compare_vcv"
