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
WAVES_SIZE = 25344                         # wav_integrated_waves: 192 waves of 128 + 4 wrap samples

# ChordBank (chord_bank.cc, the default 11-chord table) and ChordEngine (chord_engine.cc).
CHORD_SEMITONES = [
    0.00, 0.01, 11.99, 12.00,   0.00, 7.00, 7.01, 12.00,   0.00, 5.00, 7.00, 12.00,   0.00, 3.00, 7.00, 12.00,
    0.00, 3.00, 7.00, 10.00,    0.00, 3.00, 10.00, 14.00,  0.00, 3.00, 10.00, 17.00,  0.00, 2.00, 9.00, 16.00,
    0.00, 4.00, 11.00, 14.00,   0.00, 4.00, 7.00, 11.00,   0.00, 4.00, 7.00, 12.00]
CHORD_REGISTRATIONS = [
    0.0, 1.0, 0.0, 0.0, 0.0, 0.0,   1.0, 0.0, 0.0, 0.0, 0.0, 0.0,   0.5, 0.0, 0.5, 0.0, 0.0, 0.0,
    0.33, 0.0, 0.33, 0.0, 0.33, 0.0,   0.33, 0.0, 0.0, 0.33, 0.0, 0.33,   0.5, 0.0, 0.0, 0.0, 0.0, 0.5,
    0.0, 0.5, 0.0, 0.0, 0.0, 0.5,   0.0, 0.1, 0.1, 0.0, 0.2, 0.6]
# StringMachineEngine's registrations (string_machine_engine.cc).
SM_REGISTRATIONS = [
    1.0, 0.0, 0.0, 0.0, 0.0, 0.0,   0.5, 0.0, 0.5, 0.0, 0.0, 0.0,   0.4, 0.0, 0.2, 0.0, 0.4, 0.0,
    0.3, 0.0, 0.0, 0.3, 0.0, 0.4,   0.3, 0.0, 0.0, 0.0, 0.0, 0.7,   0.2, 0.0, 0.0, 0.2, 0.0, 0.6,
    0.0, 0.2, 0.1, 0.0, 0.2, 0.5,   0.0, 0.3, 0.0, 0.3, 0.0, 0.4,   0.0, 0.4, 0.0, 0.3, 0.0, 0.3,
    0.0, 0.5, 0.0, 0.5, 0.0, 0.0,   0.0, 1.0, 0.0, 0.0, 0.0, 0.0]
CHORD_FADE = [0.55, 0.47, 0.49, 0.51, 0.53]
CHORD_WAVES = [(2, 6, 1), (2, 6, 6), (2, 6, 4), (0, 6, 0), (0, 6, 1), (0, 6, 2), (0, 6, 7),
               (2, 4, 7), (2, 4, 6), (2, 4, 5), (2, 4, 4), (2, 4, 3), (2, 4, 2), (2, 4, 1), (2, 4, 0)]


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
    waves = read_table(source, "wav_integrated_waves")
    if len(waves) != WAVES_SIZE:
        raise SystemExit(f"wav_integrated_waves: {len(waves)} values, expected {WAVES_SIZE}")
    lines += [f"        waves[{i}] = {int(value)}.0;" for i, value in enumerate(waves)]
    lines += [f"        chord_semis[{i}] = {value!r};" for i, value in enumerate(CHORD_SEMITONES)]
    lines += [f"        chord_registrations[{i}] = {value!r};" for i, value in enumerate(CHORD_REGISTRATIONS)]
    lines += [f"        sm_registrations[{i}] = {value!r};" for i, value in enumerate(SM_REGISTRATIONS)]
    lines += [f"        chord_fade[{i}] = {value!r};" for i, value in enumerate(CHORD_FADE)]
    lines += [f"        chord_waves[{i}] = {(b * 64 + r * 8 + c) * 132}.0;" for i, (b, r, c) in enumerate(CHORD_WAVES)]
    lines.append(END)

    nitro = NITRO.read_text(encoding="utf-8")
    start, end = nitro.index(BEGIN.strip()), nitro.index(END.strip())
    start = nitro.rindex("\n", 0, start) + 1
    end = nitro.index("\n", end) + 1
    NITRO.write_text(nitro[:start] + "\n".join(lines) + "\n" + nitro[end:], encoding="utf-8")
    print(f"{len(lines) - 2} table values written into {NITRO.name}")


if __name__ == "__main__":
    main()
