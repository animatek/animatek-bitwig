#!/usr/bin/env python3
"""Write the lookup tables Atek Macro Synth needs into atek_macro.nitro, between its
BEGIN/END GENERATED TABLES markers (Nitro has no array literals: one assignment each).

The values come from Plaits' resources.cc (Emilie Gillet, Mutable Instruments, MIT), read
from a local clone of pichenettes/eurorack in terceros/ (outside Git).
    python gen_tables.py [path/to/plaits/resources.cc]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NITRO = HERE / "atek_macro.nitro"
DEFAULT_RESOURCES = HERE.parents[1] / "terceros/eurorack/plaits/resources.cc"
BEGIN = "        // BEGIN GENERATED TABLES (gen_tables.py, from Plaits' resources.cc; do not edit)"
END = "        // END GENERATED TABLES"

# Nitro array -> (resources.cc name, scale). The int16 waveshapers are stored divided by 32768.
FLOAT_TABLES = {
    "fm_quantizer": "lut_fm_frequency_quantizer",
    "fold": "lut_fold",
    "fold_2": "lut_fold_2",
    "svf_shift": "lut_svf_shift",
    "downsampler_fir": "lut_4x_downsampler_fir",
    "stiffness": "lut_stiffness",
}
# lookup_table_i16_table order in Plaits; the waveshaping engine reads entries 0-4.
WAVESHAPERS = ["lut_ws_inverse_tan", "lut_ws_inverse_sin", "lut_ws_linear", "lut_ws_bump", "lut_ws_double_bump"]
WAVESHAPER_SIZE = 257


def read_table(source: str, name: str) -> list[float]:
    match = re.search(rf"^const (?:float|int16_t) {name}\[\] = \{{(.*?)\}};", source, re.S | re.M)
    if not match:
        raise SystemExit(f"{name} not found in resources.cc")
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:e[-+]?\d+)?", match.group(1))]


def main() -> None:
    resources = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_RESOURCES
    source = resources.read_text(encoding="utf-8")
    lines = [BEGIN]
    for array, name in FLOAT_TABLES.items():
        for i, value in enumerate(read_table(source, name)):
            lines.append(f"        {array}[{i}] = {value!r};")
    for t, name in enumerate(WAVESHAPERS):
        values = read_table(source, name)
        if len(values) != WAVESHAPER_SIZE:
            raise SystemExit(f"{name}: {len(values)} values, expected {WAVESHAPER_SIZE}")
        for i, value in enumerate(values):
            lines.append(f"        waveshapers[{t * WAVESHAPER_SIZE + i}] = {value / 32768.0!r};")
    lines.append(END)

    nitro = NITRO.read_text(encoding="utf-8")
    start, end = nitro.index(BEGIN.strip()), nitro.index(END.strip())
    start = nitro.rindex("\n", 0, start) + 1
    end = nitro.index("\n", end) + 1
    NITRO.write_text(nitro[:start] + "\n".join(lines) + "\n" + nitro[end:], encoding="utf-8")
    print(f"{len(lines) - 2} table values written into {NITRO.name}")


if __name__ == "__main__":
    main()
