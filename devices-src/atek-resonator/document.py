"""The Atek Resonator device document: an event instrument with a Note FX chain before the
resonator and an FX chain after it, the same shell as ATEK303 and Atek Macro Synth
(note in -> Note FX -> Nitro -> ODD and EVEN chains -> mixer Nitro -> FX -> out).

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

OUT_COLOR = 0

# In the order of atek_resonator.nitro's inputs (after note_in).
PARAMETERS = [
    ("idx", "Model", "MODEL", "model",
     ["Modal", "Sympathetic Strings", "Inharmonic String", "FM Voice", "Chords", "String + Reverb"],
     "Resonator model. Modal: 64 tuned band-pass modes. Sympathetic strings: a plucked string and "
     "strings that resonate with it. Inharmonic string: a string with dispersion. FM voice: two-operator FM "
     "with an envelope. Chords: sympathetic strings tuned to a chord picked with Structure. "
     "String + reverb: the inharmonic string through a reverb", 0),
    ("idx", "Polyphony", "POLYPHONY", "polyphony", ["1", "2", "3", "4"],
     "Voices: each note strums the next one and the others keep ringing. With 2 or 4, odd and even voices "
     "go to the left and right outputs", 0),
    ("dec", "Structure", "STRUCTURE", "structure", 0.5,
     "Modal: inharmonicity, from bells to strings. Sympathetic strings: intervals of the resonating strings. "
     "Inharmonic string: dispersion and bridge. FM voice: frequency ratio. Chords: the chord"),
    ("dec", "Brightness", "BRIGHTNESS", "brightness", 0.5,
     "Brightness of the excitation and of the material. FM voice: modulation index"),
    ("dec", "Damping", "DAMPING", "damping", 0.5,
     "Decay time. Near the top it sustains forever. String + reverb: also the reverb time and amount"),
    ("dec", "Position", "POSITION", "position", 0.5,
     "Where the resonator is excited and picked up: comb filtering of the harmonics. FM voice: feedback. "
     "String + reverb: stereo width"),
    OscillatorPitch.SEMITONES,
    OscillatorPitch.RATIO_NUM,
    OscillatorPitch.RATIO_DEN,
    OscillatorPitch.DETUNE,
    ("bool", "Stereo Detune", "STEREO_DETUNE", "stereo_detune", False,
     "A second resonator for EVEN (right) with the opposite Hertz detune, as Atek Macro Synth's second voice"),
    ("dec", "Width", "WIDTH", "width", 1.0,
     "Stereo width: at 1, ODD on the left and EVEN on the right, as Rings (with 2 or 4 voices the notes "
     "alternate sides); at 0, both in the centre (mono)"),
    ("dec", "Out", "VOLUME", "volume", 0.5, "Output level"),
]

# Atek Resonator FX only, after the instrument's (the Nitro's inputs follow, then the audio input).
FX_PARAMETERS = [
    ("idx", "Strum", "STRUM_SOURCE", "strum_source", ["Input", "Notes"],
     "Input: the onsets of the input strum the resonator and Frequency sets the pitch, as Rings with "
     "STRUM and V/OCT unpatched. Notes: each note strums and sets the pitch (an instrument track)", 0),
    ("dec", "Frequency", "FREQUENCY", "frequency", 36.0,
     "Pitch with Strum on Input: semitones above C0, as Rings' FREQUENCY knob", 0.0, 60.0),
    ("dec", "Mix", "MIX", "mix", 1.0, "Dry/wet"),
]


def fx_metadata(meta):
    """An audio effect that also takes notes (as polarity's OTT, plus the note input)."""
    fields = meta["fields"]
    fields["device_type"] = v("String", "audio_to_audio")
    fields["has_audio_input"] = v("Bool", True)
    fields["suggest_for_audio_input"] = v("Bool", True)
    fields["suggest_for_note_input"] = v("Bool", False)
    return meta


def document(project, binary, mix_binary, *, fx=False, layout_path=None):
    """fx: Atek Resonator FX, the audio effect (its Nitro is built with fx_device = true)."""
    parameters = PARAMETERS + (FX_PARAMETERS if fx else [])
    layout = json.loads((layout_path or Path(__file__).parent / "layout.json").read_text(encoding="utf-8"))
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
    atoms = [shell.make_atom(spec) for spec in parameters]
    note_fx = shell.chain_slot("Note FX", "NOTE_FX", "Note effects before the resonator",
                               [wire(audio_proxy), wire(note_proxy)], notes=True,
                               color=chain_colors.get("NOTE_FX", OUT_COLOR))

    inputs = [shell.note_event_port("note_in", 0)]
    for index, (kind, _name, _ident, port, *_rest) in enumerate(parameters, 1):
        inputs.append(shell.nitro_port(port, index, 1, output=False, kind=1 if kind == "dec" else 3))
    # Atek Resonator FX's own inputs; the instrument is built without them (FX ONLY blocks).
    if fx:
        inputs.append(shell.nitro_port("in", len(inputs), 2, output=False))
    audio_in = [wire(audio_proxy)] if fx else []
    dsp = obj(1721, "nitro_atom", {
        "settings#6194": shell.settings([wire(note_fx, 1), *(wire(a) for a in atoms), *audio_in]),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "fft_order#6567": v("Byte", 0),
        "nitro_inputs#15756": v("ObjectList", shell.owned(*inputs)),
        "nitro_outputs#15757": v("ObjectList", shell.owned(shell.nitro_port("odd_out", 0, 2, output=True),
                                                           shell.nitro_port("even_out", 1, 2, output=True),
                                                           *([shell.nitro_port("dry_out", 2, 2, output=True)] if fx else []))),
        "code_storage#10421": v("ByteArray", [0, *binary]),
        "is_code_storage_binary_ast#14616": v("Bool", True),
        "use_code_path#11360": v("Bool", False), "code_path#11357": v("String", ""),
    })
    # Rings' two outputs, each with its own chain (as Multiband FX's bands), summed by a second Nitro.
    odd_fx = shell.chain_slot("Odd", "ODD_FX", "Effects on the ODD output (OUT of Rings)",
                              [wire(dsp, 0), wire(note_proxy)], notes=False, color=chain_colors.get("ODD_FX", 1))
    even_fx = shell.chain_slot("Even", "EVEN_FX", "Effects on the EVEN output (AUX of Rings)",
                               [wire(dsp, 1), wire(note_proxy)], notes=False, color=chain_colors.get("EVEN_FX", 4))
    mixer = obj(1721, "nitro_atom", {
        "settings#6194": shell.settings([wire(odd_fx, 0), wire(even_fx, 0), *([wire(dsp, 2)] if fx else [])]),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "fft_order#6567": v("Byte", 0),
        "nitro_inputs#15756": v("ObjectList", shell.owned(shell.nitro_port("odd", 0, 2, output=False),
                                                          shell.nitro_port("even", 1, 2, output=False),
                                                          *([shell.nitro_port("dry", 2, 2, output=False)] if fx else []))),
        "nitro_outputs#15757": v("ObjectList", shell.owned(shell.nitro_port("out", 0, 2, output=True))),
        "code_storage#10421": v("ByteArray", [0, *mix_binary]),
        "is_code_storage_binary_ast#14616": v("Bool", True),
        "use_code_path#11360": v("Bool", False), "code_path#11357": v("String", ""),
    })
    fx_chain = shell.chain_slot("FX", "FX", "Audio effects after the resonator", [wire(mixer, 0), wire(note_proxy)],
                          notes=False, color=chain_colors.get("FX", OUT_COLOR))
    output_proxy = shell.proxy(output=True)
    output_proxy["fields"]["settings#6194"] = shell.settings([wire(fx_chain, 0)])

    ref_of = {spec[2]: ref(atom) for spec, atom in zip(parameters, atoms)}
    # The shell's panel builder reads its tooltips and titles from its module-level PARAMETERS.
    shell.PARAMETERS = parameters
    panel = shell.main_panel(layout, ref_of, ref(note_fx), ref(fx_chain), {}, None,
                             {"ODD_FX": ref(odd_fx), "EVEN_FX": ref(even_fx)})

    identity = project["identity"]
    tags = project["presentation"]["tags"]
    body = obj(151, "device_contents", {
        "proxy_in_ports#177": v("ObjectList", shell.owned(audio_proxy, note_proxy)),
        "child_components#173": v("ObjectList", shell.owned(audio_source, *atoms, note_fx, dsp, odd_fx, even_fx, mixer, fx_chain)),
        "panels#6213": v("ObjectList", shell.owned(panel)),
        "proxy_out_ports#178": v("ObjectList", shell.owned(output_proxy)),
        "device_UUID#385": v("Uuid", identity["uuid"]), "device_name#386": v("String", project["name"]),
        "description#2057": v("String", project["presentation"]["description"]),
        "creator#387": v("String", identity["creator"]), "category#390": v("String", identity["category"]),
        "suggest_for_note_input#4846": v("Bool", not fx), "suggest_for_audio_input#4847": v("Bool", fx),
        "settings#6194": v("NullObject"), "fft_order#6566": v("Byte", 0),
        "analysis_fft_order#11047": v("Byte", 11), "analysis_fft_fall_speed#11110": v("Byte", 1),
        "device_revision#13647": v("Byte", 1), "sleep_level_threshold#1977": v("Double", -96.0),
        "sleep_level_timeout#1978": v("Double", 0.05), "prevent_sleep#14608": v("Bool", False),
        "comment#388": v("String", ""), "keywords#389": v("String", tags),
        "device_type#391": v("Byte", 0 if fx else 2), "has_been_modified#392": v("Bool", True),
        "color_tint#13354": v("Color", [0.0, 0.0, 0.0, 0.0]),
    })
    object_ids = {id(item): index for index, item in enumerate(iter_owned_objects(body), 1)}
    for wrapper, target in bindings:
        wrapper["value"] = object_ids[id(target)]

    revision = hashlib.sha1(f"{identity['uuid']}/{project['version']}".encode("utf-8")).hexdigest()
    return {
        "header": {"format_version": 3, "serialization_format": 2, "document_version": 207,
                   "object_offset": 0, "resources_offset": 0, "flags": 0},
        "metadata": fx_metadata(shell.metadata(project, revision)) if fx else shell.metadata(project, revision),
        "body": body,
        "meta_nonce": "0" * 32, "body_nonce": "0" * 32,
    }

validate_layout = shell.validate_layout  # for tools/panel_editor.py
