#!/usr/bin/env python3
"""Translate a single-component Nitro instrument into C++ so it can run outside Bitwig.

It covers the subset our devices use: scalar and array members (f64, f32, i32, bool), methods,
`init`, `process`, NoteEvent and value/audio inports, casts written `(expr).f64`, and the
stereo `out` port. The result is a struct with the inports as public members, `note_on(key)`,
`init()` and `float process(float* right)`; a driver includes it (see
devices-src/atek-resonator/test/nitro_run.cc). It is a debugging aid: Bitwig compiles Nitro
with LLVM, and f32 arithmetic here is C++ float, which may not match Bitwig's in every corner.

    python tools/nitro2cpp.py devices-src/atek-resonator/atek_resonator.nitro out.h
"""
from __future__ import annotations

import re
import sys

TYPES = {"f64": "double", "f32": "float", "i32": "int32_t", "i64": "int64_t", "bool": "bool"}


def convert_casts(text: str) -> str:
    """(expr).f64 -> ((double)(expr)), innermost first."""
    pattern = re.compile(r"\)\.(f64|f32|i32|i64)\b")
    while True:
        m = pattern.search(text)
        if not m:
            return text
        close = m.start()
        depth = 0
        i = close
        while i >= 0:
            if text[i] == ")":
                depth += 1
            elif text[i] == "(":
                depth -= 1
                if depth == 0:
                    break
            i -= 1
        inner = text[i + 1:close]
        text = text[:i] + f"(({TYPES[m.group(1)]})({inner}))" + text[m.end():]


def translate(src: str) -> str:
    src = re.sub(r"//[^\n]*", "", src)
    # A Note FX pass-through handler (`{ send note_out note_thru; }`) has nothing to run here.
    src = re.sub(r"event_inport NoteEvent (\w+) \{ send \w+ \w+; \}", "", src)
    # the NoteEvent handler
    m = re.search(r"event_inport NoteEvent (\w+)\s*\{", src)
    if m:
        start = m.end()
        depth, i = 1, start
        while depth:
            depth += {"{": 1, "}": -1}.get(src[i], 0)
            i += 1
        body = src[start:i - 1]
        name = m.group(1)
        body = body.replace(f"{name}.type == {name}.NOTE_ON", "is_on")
        body = body.replace(f"{name}.type == {name}.NOTE_OFF", "!is_on")
        # The event's key has its own name: handlers often declare a local `key` (i32 key = note_in.key),
        # which as `int32_t key = key;` would read itself, uninitialised.
        body = body.replace(f"{name}.key", "event_key").replace(f"{name}.v", "velocity")
        src = src[:m.start()] + "void note_event(bool is_on, int32_t event_key, double velocity) {" + body + "}" + src[i:]
    # Note FX pieces: a pass-through handler, note outputs (collected in `sent`) and the
    # transport inputs.
    src = re.sub(r"event_outport NoteEvent (\w+);",
                 r"struct Sent { int type, channel, key; float v; static const int NOTE_ON = 1, NOTE_OFF = 2; };"
                 r" std::vector<Sent> \1;", src)
    src = re.sub(r"send_emplace (\w+) (\w+)\s*\{", r"{ Sent \2{}; struct Push { std::vector<Sent>& to; Sent& e;"
                 r" ~Push() { to.push_back(e); } } push_\2{\1, \2};", src)
    src = re.sub(r"value_inport (\w+) (\w+) = ([^;]+);", lambda m: f"{TYPES[m.group(1)]} {m.group(2)} = {m.group(3)};", src)
    src = re.sub(r"audio_inport f64 (\w+);", r"double \1 = 0;", src)
    src = re.sub(r"\(EC\.samplerate\)\.f64", "sample_rate", src)
    src = re.sub(r"\bshould_process\s*\{[^}]*\}", "", src)
    src = re.sub(r"value_inport (\w+) (\w+);", lambda m: f"{TYPES[m.group(1)]} {m.group(2)} = 0;", src)
    src = re.sub(r"audio_inport f32 (\w+)( = [^;]+)?;", lambda m: f"float {m.group(1)}{m.group(2) or ' = 0'};", src)
    src = re.sub(r"audio_inport (\w+);", r"float \1[2] = {0, 0};", src)      # stereo input
    vector_out = re.findall(r"audio_outport f32<\d+> (\w+);", src)
    src = re.sub(r"audio_outport f32<\d+> (\w+);", r"float \1[4];", src)
    for name in vector_out:   # `port = member;` copies the four lanes
        src = re.sub(rf"\b{name} = (\w+);", rf"for (int lane = 0; lane < 4; ++lane) {name}[lane] = \1[lane];", src)
    src = re.sub(r"^(\s*)f32<(\d+)> (\w+);", r"\1float \3[\2] = {};", src, flags=re.M)
    src = re.sub(r"audio_outport f32 (\w+);", r"float \1;", src)
    stereo_out = re.findall(r"audio_outport (\w+);", src)
    src = re.sub(r"audio_outport (\w+);", r"float \1[2];", src)
    for name in stereo_out:   # `port = vector;` copies both channels
        src = re.sub(rf"\b{name} = (\w+);", rf"{name}[0] = \1[0]; {name}[1] = \1[1];", src)
    src = re.sub(r"\b(f64|f32|i32|i64|bool)\[(\d+)\] (\w+);", lambda m: f"{TYPES[m.group(1)]} {m.group(3)}[{m.group(2)}] = {{}};", src)
    src = re.sub(r"\bf32<> (\w+) = ([A-Za-z_]\w*);", r"float \1[2] = {\2[0], \2[1]};", src)  # copy a port
    src = re.sub(r"\bf32<> (\w+) = [^;]+;", r"float \1[2] = {0, 0};", src)
    src = re.sub(r"\(EC\.samplerate\)\.f64", "sample_rate", src)
    src = convert_casts(src)
    for k, v in TYPES.items():
        src = re.sub(rf"\b{k}\b", v, src)
    src = re.sub(r"^component (\w+)\s*\{", r"struct \1 {\n    double sample_rate = 48000.0;", src, flags=re.M)
    src = re.sub(r"\n( +)init\s*\n", r"\n\1void init()\n", src)
    src = re.sub(r"\n( +)process\s*\n", r"\n\1void process()\n", src)
    # Structs declared inside the component keep working; close the struct.
    src = src.rstrip()
    assert src.endswith("}")
    src = src + ";\n"
    header = "#pragma once\n#include <cmath>\n#include <cstdint>\n#include <vector>\nusing namespace std;\n"
    return header + src


def main() -> int:
    text = open(sys.argv[1], encoding="utf-8").read()
    open(sys.argv[2], "w", encoding="utf-8").write(translate(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
