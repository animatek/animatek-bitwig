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


# ---- six-operator FM (DX7 patches): unpacked patches and compiled algorithms ----
FM_PATCH_STRIDE = 144   # per patch: 6 operators x 21 fields, then pitch envelope, algorithm, LFO
FM_OP_STRIDE = 21       # rate[4] level[4] break_point left_depth right_depth left_curve right_curve
                        # rate_scaling amp_mod_sens velocity_sens level mode coarse fine detune
FM_COARSE = [-12.0, 0.0, 12.0, 19.019550, 24.0, 27.863137, 31.019550, 33.688259, 36.0, 38.039100, 39.863137,
             41.513180, 43.019550, 44.405276, 45.688259, 46.882687, 48.0, 49.049554, 50.039100, 50.975130,
             51.863137, 52.707809, 53.513180, 54.282743, 55.019550, 55.726274, 56.405276, 57.058650, 57.688259,
             58.295772, 58.882687, 59.450356]                                  # dx_units.cc
FM_AMS = [0.0, 0.2588, 0.4274, 1.0]
FM_PMS = [0.0, 0.0781250, 0.1562500, 0.2578125, 0.4296875, 0.7187500, 1.1953125, 2.0]
FM_CUBE_ROOT = [0.0, 0.39685062976, 0.5, 0.57235744065, 0.62996081605, 0.67860466725, 0.72112502092,
                0.75914745216, 0.79370070937, 0.82548197054, 0.85498810729, 0.88258719406, 0.90856038354,
                0.93312785379, 0.95646563396, 0.97871693135, 1.0]


def read_bytes(source: str, name: str) -> list[int]:
    match = re.search(rf"^const uint8_t {name}\[\] = \{{(.*?)\}};", source, re.S | re.M)
    if not match:
        raise SystemExit(f"{name} not found in resources.cc")
    return [int(x, 0) for x in re.findall(r"0x[0-9a-fA-F]+|\d+", match.group(1))]


def unpack_patch(d: list[int]) -> list[float]:
    """fm::Patch::Unpack, flattened."""
    out = []
    for i in range(6):
        o = d[i * 17:(i + 1) * 17]
        out += [min(o[j] & 0x7f, 99) for j in range(4)] + [min(o[4 + j] & 0x7f, 99) for j in range(4)]
        out += [min(o[8] & 0x7f, 99), min(o[9] & 0x7f, 99), min(o[10] & 0x7f, 99), o[11] & 3, (o[11] >> 2) & 3,
                o[12] & 7, o[13] & 3, (o[13] >> 2) & 7, min(o[14] & 0x7f, 99), o[15] & 1, (o[15] >> 1) & 0x1f,
                min(o[16] & 0x7f, 99), min((o[12] >> 3) & 0xf, 14)]
    out += [min(d[102 + j] & 0x7f, 99) for j in range(4)] + [min(d[106 + j] & 0x7f, 99) for j in range(4)]
    out += [d[110] & 0x1f, d[111] & 7, (d[111] >> 3) & 1]
    out += [min(d[112] & 0x7f, 99), min(d[113] & 0x7f, 99), min(d[114] & 0x7f, 99), min(d[115] & 0x7f, 99),
            d[116] & 1, min((d[116] >> 1) & 7, 5), d[116] >> 4]
    assert len(out) == 6 * FM_OP_STRIDE + 18
    return out + [0] * (FM_PATCH_STRIDE - len(out))


def fm_algorithms(algorithms_cc: Path) -> list[list[int]]:
    """Algorithms<6>::opcodes_ from algorithms.cc, evaluated with its macros."""
    text = algorithms_cc.read_text(encoding="utf-8")
    body = text[text.index("Algorithms<6>::opcodes_"):]
    body = body[body.index("= {") + 3:body.index("};")]
    env = {"MOD": lambda n: n << 4, "ADD": lambda n: n | 0x04, "OUT": lambda n: n}
    env.update(FB_SRC=0x40, FB_DST=3 << 4, NO_MOD=0, OUTPUT=0x04)
    env["FB"] = env["FB_SRC"] | env["FB_DST"]
    algos = []
    for block in re.findall(r"\{(.*?)\}", body, re.S):
        exprs = [e for e in (re.sub(r"//.*", "", l).strip().rstrip(",") for l in block.splitlines()) if e]
        algos.append([eval(e, env) for e in exprs])
    assert len(algos) == 32 and all(len(a) == 6 for a in algos)
    return algos


FM_RENDERERS = {(1, -2, False), (1, -2, True), (1, -1, False), (1, -1, True), (1, 0, False), (1, 0, True),
                (3, 2, True), (2, 1, True)}   # Algorithms<6>::renderers_


def fm_compile(ops: list[int]) -> list[int]:
    """Algorithms<6>::Compile: per operator (n, modulation source, additive, input, output), n 0 = skipped."""
    calls = [0] * 30
    i = 0
    while i < 6:
        opcode, n = ops[i], 1
        while i + n < 6:
            frm, to = ops[i + n - 1], (ops[i + n] & 0x30) >> 4
            if (frm & 0x04) or (frm & 0x03) != to:
                if to == (opcode & 0x03):
                    n = 1
                break
            n += 1
        for _ in range(2):
            out_opcode = ops[i + n - 1]
            additive = bool(out_opcode & 0x04)
            if not opcode & 0x30:
                src = -1
            elif (opcode & 0x30) != 0x30:
                src = -2
            else:
                src = -3
                for j in range(n):
                    if ops[i + j] & 0x40:
                        src = j
            if (n, src, additive) in FM_RENDERERS:
                calls[i * 5:i * 5 + 5] = [n, src, int(additive), (opcode & 0x30) >> 4, out_opcode & 0x03]
                break
            if n != 1:
                n = 1
        i += n
    return calls


# ---- speech: phoneme tables and the LPC word banks, decoded to frames ----
LPC_FRAMES_SIZE = 30144                    # 2512 frames x 12
SPEECH_MAX_WORDS = 33                       # word boundaries per bank (kLPCSpeechSynthMaxWords + 1)


def c_numbers(path: Path, start: str) -> list[int]:
    """The integers of the C array that starts at `start` (comments removed)."""
    text = path.read_text(encoding="utf-8")
    i = text.index(start)
    body = re.sub(r"//[^\n]*", "", text[text.index("{", i) + 1:text.index("};", i)])
    return [int(x, 0) for x in re.findall(r"-?0x[0-9a-fA-F]+|-?\d+", body)]


def c_floats(path: Path, start: str) -> list[float]:
    text = path.read_text(encoding="utf-8")
    i = text.index(start)
    body = re.sub(r"//[^\n]*", "", text[text.index("{", i) + 1:text.index("};", i)])
    return [float(x) for x in re.findall(r"-?\d+\.\d+", body)]


def decode_word_bank(data: list[int], luts: dict) -> tuple[list[list[int]], list[int]]:
    """LPCSpeechSynthWordBank::Load: TMS5220-style bit stream to frames
    (energy, period, k0..k9) and the first frame of every word."""
    state = {"pos": 0, "available": 0, "bits": 0}

    def reverse(b: int) -> int:
        b = ((b >> 4) | (b << 4)) & 0xff
        b = ((b & 0xcc) >> 2) | ((b & 0x33) << 2)
        return ((b & 0xaa) >> 1) | ((b & 0x55) << 1)

    def get(n: int) -> int:
        shift = n
        if n > state["available"]:
            state["bits"] = (state["bits"] << state["available"]) & 0xffff
            shift -= state["available"]
            state["bits"] |= reverse(data[state["pos"]])
            state["pos"] += 1
            state["available"] += 8
        state["bits"] = (state["bits"] << shift) & 0xffff
        result = state["bits"] >> 8
        state["bits"] &= 0xff
        state["available"] -= n
        return result

    frames: list[list[int]] = []
    bounds: list[int] = []
    while state["pos"] < len(data):
        bounds.append(len(frames))
        state["available"] = state["bits"] = 0
        frame = [0] * 12
        while True:
            energy = get(4)
            if energy == 0:
                frame[0] = 0
            elif energy == 0xf:
                while state["available"]:
                    get(1)
                break
            else:
                frame[0] = luts["energy"][energy]
                repeat = get(1)
                frame[1] = luts["period"][get(6)]
                if not repeat:
                    bits = (5, 5, 4, 4) + ((4, 4, 4, 3, 3, 3) if frame[1] else ())
                    for k, n in enumerate(bits):
                        frame[2 + k] = luts["k"][k][get(n)]
            frames.append(list(frame))
    bounds.append(len(frames))
    return frames, bounds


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
    patches = []
    for bank in range(3):
        data = read_bytes(source, f"syx_bank_{bank}")
        if len(data) != 4096:
            raise SystemExit(f"syx_bank_{bank}: {len(data)} bytes, expected 4096")
        for i in range(32):
            patches += unpack_patch(data[i * 128:(i + 1) * 128])
    lines += [f"        fm_patches[{i}] = {v}.0;" for i, v in enumerate(patches)]
    algos = fm_algorithms(resources.parent / "dsp/fm/algorithms.cc")
    calls = [c for ops in algos for c in fm_compile(ops)]
    lines += [f"        fm_calls[{i}] = {v}.0;" for i, v in enumerate(calls)]
    lines += [f"        fm_is_modulator[{a * 6 + i}] = {1 if op & 0x03 else 0}.0;" for a, ops in enumerate(algos) for i, op in enumerate(ops)]
    sine = read_table(source, "lut_sine")
    lines += [f"        fm_sine[{i}] = {v!r};" for i, v in enumerate(sine[:513])]
    for name, values in (("fm_coarse", FM_COARSE), ("fm_ams", FM_AMS), ("fm_pms", FM_PMS), ("fm_cube_root", FM_CUBE_ROOT)):
        lines += [f"        {name}[{i}] = {v!r};" for i, v in enumerate(values)]
    speech = resources.parent / "dsp/speech"
    naive = c_numbers(speech / "naive_speech_synth.cc", "NaiveSpeechSynth::phonemes_")
    sam = c_numbers(speech / "sam_speech_synth.cc", "SAMSpeechSynth::phonemes_[]")
    sam_amp = c_floats(speech / "sam_speech_synth.cc", "SAMSpeechSynth::formant_amplitude_lut[]")
    lpc_phonemes = c_numbers(speech / "lpc_speech_synth_phonemes.cc", "LPCSpeechSynthController::phonemes_")
    excitation = c_numbers(resources, "const int8_t lut_lpc_excitation_pulse[]")
    controller = speech / "lpc_speech_synth_controller.cc"
    luts = {"energy": c_numbers(controller, "energy_lut_[16]"), "period": c_numbers(controller, "period_lut_[64]"),
            "k": [c_numbers(controller, f"k{i}_lut_[") for i in range(10)]}
    sizes = (len(naive), len(sam), len(sam_amp), len(lpc_phonemes), len(excitation))
    if sizes != (250, 108, 16, 180, 640):
        raise SystemExit(f"speech tables: unexpected sizes {sizes}")
    lines += [f"        speech_naive[{i}] = {v}.0;" for i, v in enumerate(naive)]
    lines += [f"        speech_sam[{i}] = {v}.0;" for i, v in enumerate(sam)]
    lines += [f"        speech_sam_amp[{i}] = {v!r};" for i, v in enumerate(sam_amp)]
    lines += [f"        lpc_phonemes[{i}] = {v}.0;" for i, v in enumerate(lpc_phonemes)]
    lines += [f"        lpc_excitation[{i}] = {v}.0;" for i, v in enumerate(excitation)]
    words = speech / "lpc_speech_synth_words.cc"
    first_frame = 0
    for bank in range(5):
        frames, bounds = decode_word_bank(c_numbers(words, f"const uint8_t bank_{bank}[]"), luts)
        if len(bounds) > SPEECH_MAX_WORDS:
            raise SystemExit(f"word bank {bank}: {len(bounds) - 1} words")
        lines.append(f"        lpc_bank_first[{bank}] = {first_frame}.0;")
        lines.append(f"        lpc_bank_frames[{bank}] = {len(frames)}.0;")
        lines.append(f"        lpc_bank_words[{bank}] = {len(bounds) - 1}.0;")
        lines += [f"        lpc_bounds[{bank * SPEECH_MAX_WORDS + i}] = {b}.0;" for i, b in enumerate(bounds)]
        lines += [f"        lpc_frames[{(first_frame + i) * 12 + j}] = {v}.0;"
                  for i, frame in enumerate(frames) for j, v in enumerate(frame)]
        first_frame += len(frames)
    if first_frame * 12 > LPC_FRAMES_SIZE:
        raise SystemExit(f"{first_frame} LPC frames do not fit")
    lines.append(END)

    nitro = NITRO.read_text(encoding="utf-8")
    start, end = nitro.index(BEGIN.strip()), nitro.index(END.strip())
    start = nitro.rindex("\n", 0, start) + 1
    end = nitro.index("\n", end) + 1
    NITRO.write_text(nitro[:start] + "\n".join(lines) + "\n" + nitro[end:], encoding="utf-8")
    print(f"{len(lines) - 2} table values written into {NITRO.name}")


if __name__ == "__main__":
    main()
