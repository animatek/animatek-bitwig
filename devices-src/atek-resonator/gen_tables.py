#!/usr/bin/env python3
"""Write the lookup tables Atek Resonator needs into atek_resonator.nitro, between its
BEGIN/END GENERATED TABLES markers (Nitro has no array literals: one assignment each).

The values come from Rings' resources.cc and stmlib's units.cc (Emilie Gillet, Mutable
Instruments, MIT), read from the local clones in terceros/ (outside Git). They are float
tables in the module, so each value is rounded to float32 as the C++ compiler does.
    python gen_tables.py
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "test"))
import rings_port  # noqa: E402  (reads the same tables)

NITRO = HERE / "atek_resonator.nitro"
BEGIN = "        // BEGIN GENERATED TABLES (gen_tables.py, from Rings' resources.cc and stmlib; do not edit)"
END = "        // END GENERATED TABLES"

TABLES = {
    "lut_sine": rings_port.LUT_SINE,
    "lut_4_decades": rings_port.LUT_4_DECADES,
    "lut_svf_shift": rings_port.LUT_SVF_SHIFT,
    "lut_stiffness": rings_port.LUT_STIFFNESS,
    "lut_fm_quantizer": rings_port.LUT_FM_QUANTIZER,
    "pitch_high": rings_port.PITCH_HIGH,
    "pitch_low": rings_port.PITCH_LOW,
}


def f32(x: float) -> float:
    return struct.unpack("f", struct.pack("f", x))[0]


def literal(x: float) -> str:
    text = repr(f32(x))
    return text if ("." in text or "e" in text or "inf" in text) else text + ".0"


def main() -> int:
    lines = [BEGIN]
    for name, values in TABLES.items():
        for i, x in enumerate(values):
            lines.append(f"        {name}[{i}] = {literal(x)};")
    # Bryan Noll's chord table (part.cc, BRYAN_CHORDS): [polyphony - 1][chord][string], 8 strings.
    for p, chords in enumerate(rings_port.BRYAN_CHORDS):
        for c, chord in enumerate(chords):
            for s, x in enumerate(chord):
                lines.append(f"        chords[{(p * 11 + c) * 8 + s}] = {literal(float(x))};")
    lines.append(END)
    text = NITRO.read_text(encoding="utf-8")
    start = text.index(BEGIN)
    stop = text.index(END) + len(END)
    NITRO.write_text(text[:start] + "\n".join(lines) + text[stop:], encoding="utf-8")
    print(f"{len(lines) - 2} table entries written into {NITRO.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
