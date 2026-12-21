"""The Atek Macro Synth device document: an event instrument with a Note FX chain before the engine
and an FX chain after it, the same shell as ATEK303 (note in -> Note FX -> Nitro -> FX -> out).

The shell helpers (proxies, chains, panel items) come from ../atek303/document.py, which has
been tested in Bitwig 6.1.7; this file only declares the parameters, the outputs and the panel.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import atek303.document as shell
from devices.common.document_graph import iter_owned_objects
from devices.common.panel_helpers import connection, obj, value as v
from shared.oscillator_pitch import OscillatorPitch

ENGINE_COLOR, LPG_COLOR, ENV_COLOR, OUT_COLOR = 1, 3, 4, 0

# In the order of atek_macro.nitro's inputs (after note_in).
PARAMETERS = [
    ("idx", "Engine", "ENGINE", "engine", ["Virtual Analog", "Waveshaping", "FM", "String", "Modal", "Bass Drum", "Snare", "Hi-Hat",
      "Swarm", "Particle", "Noise",
      "VA Filter", "Phase Distortion", "Additive", "Grain",
      "Chords", "Wavetable", "Wave Terrain", "String Machine", "Chiptune",
      "Six-Op FM 1", "Six-Op FM 2", "Six-Op FM 3", "Speech"],
     "Synthesis engine", 0),
    OscillatorPitch.SEMITONES,
    OscillatorPitch.RATIO_NUM,
    OscillatorPitch.RATIO_DEN,
    OscillatorPitch.DETUNE,
    OscillatorPitch.STEREO_DETUNE,
    ("dec", "Harmonics", "HARMONICS", "harmonics", 0.5,
     "VA: detune. Waveshaping: waveshaper. FM: ratio. String/Modal: inharmonicity. Bass drum: attack FM and "
     "drive. Snare/Hi-hat: noise amount. Swarm: pitch spread. Particle: frequency spread. Noise: filter shape. "
     "VA filter: resonance. Phase distortion: ratio. Additive: bumps. Grain: formant ratio. Chords/String machine/"
     "Chiptune: chord. Wavetable: bank. Wave terrain: terrain. Six-op FM: patch. Speech: voice and word bank"),
    ("dec", "Timbre", "TIMBRE", "timbre", 0.5,
     "VA: pulse width and sync. Waveshaping: wavefolder. FM: index. String/Modal: brightness. Drums: tone. "
     "Swarm: grain density. Particle: density. Noise: clock rate. VA filter: cutoff. Phase distortion: index. "
     "Additive: brightness. Grain: formant. Chords: inversion. Wavetable: row. Wave terrain: path size. "
     "String machine: filter and chorus. Chiptune: inversion or arpeggio. Six-op FM: brightness. Speech: formants"),
    ("dec", "Morph", "MORPH", "morph", 0.5,
     "VA: saw shape. Waveshaping: asymmetry. FM: feedback. String/Modal: decay. Drums: decay. "
     "Swarm: grain size. Particle: resonance and diffusion. Noise: resonance. VA filter: waveform. "
     "Phase distortion: shape. Additive: slope. Grain: shape. Chords: waveform. Wavetable: column. "
     "Wave terrain: path offset. String machine: registration. Chiptune: pulse width. Six-op FM: envelope. "
     "Speech: phoneme or word"),
    ("dec", "Pitch Env", "FM_ENV", "fm_env", 0.0, "Internal envelope to pitch (up to 4 octaves)", -1.0, 1.0),
    ("dec", "Timbre Env", "TIMBRE_ENV", "timbre_env", 0.0, "Internal envelope to Timbre", -1.0, 1.0),
    ("dec", "Morph Env", "MORPH_ENV", "morph_env", 0.0, "Internal envelope to Morph", -1.0, 1.0),
    ("dec", "Decay", "DECAY", "decay", 0.5, "Decay of the low-pass gate and of the internal envelope"),
    ("dec", "Colour", "LPG_COLOUR", "lpg_colour", 0.5, "Low-pass gate colour: VCA at 0, more filter towards 1"),
    ("bool", "LPG", "LPG_ON", "lpg_on", True,
     "Low-pass gate on: each note pings it. Off: the oscillator runs freely, as Plaits with TRIG unpatched"),
    ("dec", "Aux", "AUX_MIX", "aux_mix", 0.0, "Crossfade from OUT to the AUX output (detuned sync pair)"),
    ("dec", "Out", "VOLUME", "volume", 0.5, "Output level"),
]


def document(project, binary):
    layout = json.loads((Path(__file__).parent / "layout.json").read_text(encoding="utf-8"))
    items = [item for sec in layout["sections"] for item in sec["items"]]
    chain_colors = {item["chain"]: item["color"] for item in items if item["type"] == "chain" and "color" in item}
    bindings = []

    def ref(target):
        wrapper = v("ObjectRef", 0)
        bindings.append((wrapper, target))
        return wrapper

    def wire(target, port=0):
        entry = connection(port=port)
        entry["Object"]["fields"]["source_component#248"] = ref(target)
        return entry

    audio_proxy = shell.proxy()
    note_proxy = shell.proxy(note=True)
    audio_source = obj(2000, "audio_source_atom", {
        "settings#6194": shell.settings([wire(audio_proxy)]), "channel_count#607": v("Byte", 0),
        "oversampling#608": v("Byte", 0), "port_color#10378": v("Int16", 999),
        "name#3639": v("String", "In"), "preset_identifier#3640": v("String", "IN"),
    })
    atoms = [shell.make_atom(spec) for spec in PARAMETERS]
    note_fx = shell.chain_slot("Note FX", "NOTE_FX", "Note effects before the engine",
                               [wire(audio_proxy), wire(note_proxy)], notes=True,
                               color=chain_colors.get("NOTE_FX", OUT_COLOR))

    inputs = [shell.note_event_port("note_in", 0)]
    for index, (kind, _name, _ident, port, *_rest) in enumerate(PARAMETERS, 1):
        inputs.append(shell.nitro_port(port, index, 1, output=False, kind=1 if kind == "dec" else 3))
    dsp = obj(1721, "nitro_atom", {
        "settings#6194": shell.settings([wire(note_fx, 1), *(wire(a) for a in atoms)]),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "fft_order#6567": v("Byte", 0),
        "nitro_inputs#15756": v("ObjectList", shell.owned(*inputs)),
        "nitro_outputs#15757": v("ObjectList", shell.owned(
            shell.nitro_port("out", 0, 2, output=True), shell.nitro_port("mod_out", 1, 1, output=True),
            shell.nitro_port("icon_out", 2, 4, output=True),
        )),
        "code_storage#10421": v("ByteArray", [0, *binary]),
        "is_code_storage_binary_ast#14616": v("Bool", True),
        "use_code_path#11360": v("Bool", False), "code_path#11357": v("String", ""),
    })
    wants_mod = any(it["type"] == "modsource" for it in items)
    mod = shell.modulation_atom("LPG", "LPG_OUT", [wire(dsp, 1)]) if wants_mod else None
    fx = shell.chain_slot("FX", "FX", "Audio effects after the engine", [wire(dsp, 0), wire(note_proxy)],
                          notes=False, color=chain_colors.get("FX", OUT_COLOR))
    # The engine icon next to the selector: a SkSL drawing fed with the engine index.
    icon_display = obj(5512, "", {
        "settings#6194": shell.settings([wire(dsp, 2), *(connection() for _ in range(8))]),
        "channel_count#607": v("Byte", 0), "name#374": v("String", ""),
        "prevent_parent_from_sleeping#11002": v("Bool", False),
        "preset_identifier#701": v("String", "ENGINE_ICON"),
        "#16316": v("WideString", (Path(__file__).parent / "engine_icon.sksl").read_text(encoding="utf-8")),
    })
    output_proxy = shell.proxy(output=True)
    output_proxy["fields"]["settings#6194"] = shell.settings([wire(fx, 0)])

    ref_of = {spec[2]: ref(atom) for spec, atom in zip(PARAMETERS, atoms)}
    mod_ref = ref(mod) if mod else None
    # The shell's panel builder reads its tooltips and titles from its module-level PARAMETERS.
    shell.PARAMETERS = PARAMETERS
    panel = shell.main_panel(layout, ref_of, ref(note_fx), ref(fx), {("engine_icon", None): ref(icon_display)}, mod_ref)

    identity = project["identity"]
    tags = project["presentation"]["tags"]
    body = obj(151, "device_contents", {
        "proxy_in_ports#177": v("ObjectList", shell.owned(audio_proxy, note_proxy)),
        "child_components#173": v("ObjectList", shell.owned(audio_source, *atoms, note_fx, dsp, icon_display,
                                                           *([mod] if mod else []), fx)),
        "panels#6213": v("ObjectList", shell.owned(panel)),
        "proxy_out_ports#178": v("ObjectList", shell.owned(output_proxy)),
        "device_UUID#385": v("Uuid", identity["uuid"]), "device_name#386": v("String", project["name"]),
        "description#2057": v("String", project["presentation"]["description"]),
        "creator#387": v("String", identity["creator"]), "category#390": v("String", identity["category"]),
        "suggest_for_note_input#4846": v("Bool", True), "suggest_for_audio_input#4847": v("Bool", False),
        "settings#6194": v("NullObject"), "fft_order#6566": v("Byte", 0),
        "analysis_fft_order#11047": v("Byte", 11), "analysis_fft_fall_speed#11110": v("Byte", 1),
        "device_revision#13647": v("Byte", 1), "sleep_level_threshold#1977": v("Double", -96.0),
        "sleep_level_timeout#1978": v("Double", 0.05), "prevent_sleep#14608": v("Bool", False),
        "comment#388": v("String", ""), "keywords#389": v("String", tags),
        "device_type#391": v("Byte", 2), "has_been_modified#392": v("Bool", True),
        "color_tint#13354": v("Color", [0.0, 0.0, 0.0, 0.0]),
    })
    object_ids = {id(item): index for index, item in enumerate(iter_owned_objects(body), 1)}
    for wrapper, target in bindings:
        wrapper["value"] = object_ids[id(target)]

    revision = hashlib.sha1(f"{identity['uuid']}/{project['version']}".encode("utf-8")).hexdigest()
    return {
        "header": {"format_version": 3, "serialization_format": 2, "document_version": 207,
                   "object_offset": 0, "resources_offset": 0, "flags": 0},
        "metadata": shell.metadata(project, revision), "body": body,
        "meta_nonce": "0" * 32, "body_nonce": "0" * 32,
    }

validate_layout = shell.validate_layout  # for tools/panel_editor.py
