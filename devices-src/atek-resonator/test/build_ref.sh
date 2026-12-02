#!/bin/sh
# Builds rings_ref (the real Rings DSP) into $1 (default: ./rings_ref).
# Needs terceros/eurorack (Rings) and terceros/stmlib, outside Git.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
T="$HERE/../../../terceros"
OUT=${1:-$HERE/rings_ref}
INC=$(mktemp -d)
ln -s "$T/eurorack/rings" "$INC/rings"
ln -s "$T/stmlib" "$INC/stmlib"
g++ -O2 -DTEST -std=c++11 -w -I"$INC" -o "$OUT" "$HERE/rings_ref.cc" \
  "$INC/rings/dsp/part.cc" "$INC/rings/dsp/resonator.cc" "$INC/rings/dsp/string.cc" \
  "$INC/rings/dsp/fm_voice.cc" "$INC/rings/resources.cc" \
  "$INC/stmlib/dsp/units.cc" "$INC/stmlib/utils/random.cc"
rm -rf "$INC"
echo "$OUT"
