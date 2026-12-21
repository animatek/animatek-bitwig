"""The ATEK303 SEQ device document: a Note FX that generates acid lines in time with Bitwig.

note in -> Nitro (pass-through + generated notes) -> note out. The beat position comes from a
transport component, as in polarity's Step Sequencer (Bitwig 6.1.7 collection): its outputs are
playing (bool), the beat time (double precision) and beats per frame. The note proxies, the
port records and the root fields follow that device; the shell helpers (parameter atoms,
panel items) come from ../atek303/document.py.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import atek303.document as shell
from devices.common.document_graph import iter_owned_objects
from devices.common.panel_helpers import connection, grid_layout, obj, value as v

RATES = ["1/4", "1/8", "1/16", "1/32", "1/8 D|Dotted 1/8", "1/16 D|Dotted 1/16",
         "1/4 T|Triplet 1/4", "1/8 T|Triplet 1/8", "1/16 T|Triplet 1/16"]
ROOTS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
SCALES = ["Acid|Minor pentatonic", "Minor|Natural minor", "Phrygian", "Harmonic|Harmonic minor",
          "Dorian", "Blues", "Major", "Chromatic"]
OCTAVES = ["C0", "C1", "C2", "C3"]

# In the order of atek303_seq.nitro's inputs (the transport and note ports come after).
PARAMETERS = [
    # A settable decimal shown without decimals, so the acid face can write it (Bitwig has no settable
    # integer). A new identifier: the integer SEED of the first builds must not change type.
    ("dec", "Seed", "PATTERN_SEED", "seed", 1.0,
     "The pattern's seed: every value is another line, and the acid face picks one at random. "
     "With the seed fixed, the knobs reshape the same line", 1.0, 9999.0),
    ("int", "Steps", "STEPS", "steps", 16, "How many steps of the 64-step pattern play", 1, 64),
    ("idx", "Rate", "RATE", "rate", RATES, "Step length", 2),
    ("dec", "Gate", "GATE_LEN", "gate_len", 0.85, "Note length of an unslid step, in steps", 0.05, 1.0),
    ("dec", "Density", "DENSITY", "density", 0.65,
     "How many steps play. With the seed fixed, more density only adds notes", 0.05, 1.0),
    ("dec", "Range", "RANGE", "spread", 0.45, "Octave jumps, and the span of the line: one to three octaves"),
    ("dec", "Accent", "ACCENT", "accent_amount", 0.6,
     "How many notes are accented (sent with velocity 127; the rest with 80)"),
    ("dec", "Slide", "SLIDE", "slide_amount", 0.5,
     "How many notes slide into the next (the next note starts before this one ends)"),
    ("idx", "Root", "ROOT", "root", ROOTS, "Root note"),
    ("idx", "Scale", "SCALE", "scale", SCALES, "Scale. The pattern keeps its degrees when it changes"),
    ("idx", "Octave", "OCTAVE", "octave", OCTAVES, "Octave of the root (Bitwig names: C1 is MIDI note 36)", 1),
]
FACE_TOOLTIP = "New random pattern: a random Seed, as GENERATE on the VCV module"
NATIVE_NOTE_EVENT_TYPE = "{i32, i32, i32, float, i32, i32, i32, [ 16 x i8 ]}"
TRANSPORT_PORTS = [("transport_playing", 3, False), ("beat_time", 1, True), ("beats_per_frame", 1, False)]

validate_layout = shell.validate_layout


def note_port(name, index, *, output):
    """A NoteEvent port as polarity's Step Sequencer records it: no channels, the LLVM struct type."""
    port = shell.nitro_port(name, index, 0, output=output, kind=2)
    port["fields"]["event_size#8565"] = v("Byte", 44)
    port["fields"]["event_type#8566"] = v("String", NATIVE_NOTE_EVENT_TYPE)
    return port


def note_output_proxy(connections):
    port = obj(61, "note_port", {
        "name#498": v("String", ""), "description#4741": v("String", ""),
        "decorated_name#499": v("String", " Note in"), "is_inport#500": v("Bool", True),
        "is_optional#1384": v("Bool", False), "exclude_from_graph#7174": v("Bool", False),
        "oversampling#13326": v("Byte", 0),
    })
    return obj(50, "proxy_out_port_component", {
        "settings#6194": shell.settings(connections), "port#301": v("Object", port),
    })


def metadata(project, revision):
    meta = shell.metadata(project, revision)
    fields = meta["fields"]
    # As polarity's Note FX writes them (its shell starts from an audio effect).
    for key, value in {"device_type": "note_to_note", "has_audio_input": True, "has_audio_output": True,
                       "has_note_input": False, "has_note_output": True,
                       "revision_no": project["revision"]}.items():
        fields[key]["value"] = value
    return meta


def seed_atom(spec):
    """A settable decimal, as the dice of polarity's devices write; no decimals shown, as Chord Arp's
    ranks (digits 0 in #297). It can be automated, not modulated."""
    atom = shell.make_atom(spec)
    atom.update(class_id=2037, class_name="settable_decimal_value_atom")
    atom["fields"]["allow_modulation#7490"] = v("Bool", False)
    value_type = atom["fields"]["value_type#702"]["value"]["fields"]
    value_type["parameter_smoothing#4433"] = v("Bool", False)
    value_type["#297"] = v("Byte", 0)
    return atom


def drawing_model(ident, filename, connections):
    """A panel drawing: the shader and the Nitro output it reads, as the drawings of ATEK303."""
    shader = (Path(__file__).parent / filename).read_text(encoding="utf-8")
    return obj(5512, "", {
        "settings#6194": shell.settings([*connections, *(connection() for _ in range(9 - len(connections)))]),
        "channel_count#607": v("Byte", 0), "name#374": v("String", ""),
        "prevent_parent_from_sleeping#11002": v("Bool", False),
        "preset_identifier#701": v("String", f"{ident}_{hashlib.sha256(shader.encode()).hexdigest()[:12].upper()}"),
        "#16316": v("WideString", shader),
    })


def document(project, binaries):
    layout = json.loads((Path(__file__).parent / "layout.json").read_text(encoding="utf-8"))
    bindings = []

    def ref(target):
        wrapper = v("ObjectRef", 0)
        bindings.append((wrapper, "value", target))
        return wrapper

    def wire(target, port=0):
        entry = connection(port=port)
        entry["Object"]["fields"]["source_component#248"] = ref(target)
        return entry

    audio_proxy = shell.proxy()
    note_proxy = shell.proxy(note=True)
    transport = obj(1839, "transport_component", {
        "settings#6194": shell.settings(),
        "use_double_precision_beattime#10070": v("Bool", True),
    })
    atoms = [seed_atom(spec) if spec[2] == "PATTERN_SEED" else shell.make_atom(spec) for spec in PARAMETERS]
    seed = atoms[[spec[2] for spec in PARAMETERS].index("PATTERN_SEED")]

    # The acid face: a trigger into a small Nitro core that writes Seed and drives the drawing.
    trigger = obj(239, "trigger_value_atom", {
        "settings#6194": shell.settings(), "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "preset_identifier#701": v("String", "GENERATE"), "name#374": v("String", "Generate"),
        "short_name#821": v("String", "Generate"),
    })
    trigger_port = shell.nitro_port("generate", 0, 1, output=False, kind=2)
    trigger_port["fields"]["event_type#8566"] = v("String", "void")
    roll_port = shell.nitro_port("seed", 0, 1, output=True, kind=2)
    roll_port["fields"]["event_size#8565"] = v("Byte", 4)
    roll_port["fields"]["event_type#8566"] = v("String", "f32")
    roller = obj(1721, "nitro_atom", {
        "settings#6194": shell.settings([wire(trigger)]),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "fft_order#6567": v("Byte", 0),
        "nitro_inputs#15756": v("ObjectList", shell.owned(trigger_port)),
        "nitro_outputs#15757": v("ObjectList", shell.owned(roll_port, shell.nitro_port("face", 1, 4, output=True))),
        "code_storage#10421": v("ByteArray", [0, *binaries["atek303_seq_roll"]]),
        "is_code_storage_binary_ast#14616": v("Bool", True),
        "use_code_path#11360": v("Bool", False), "code_path#11357": v("String", ""),
    })
    seed["fields"]["settings#6194"] = shell.settings([wire(roller, 0)])
    face_drawing = drawing_model("ACID_FACE", "acid_face.sksl", [wire(roller, 1)])

    inputs = []
    for index, (kind, _name, _ident, port, *_rest) in enumerate(PARAMETERS):
        inputs.append(shell.nitro_port(port, index, 1, output=False, kind=1 if kind == "dec" else 3))
    for offset, (port, kind, double) in enumerate(TRANSPORT_PORTS):
        info = shell.nitro_port(port, len(PARAMETERS) + offset, 1, output=False, kind=kind)
        info["fields"]["is_double_precision#10071"] = v("Bool", double)
        inputs.append(info)
    inputs.append(note_port("note_thru", len(PARAMETERS) + len(TRANSPORT_PORTS), output=False))

    dsp = obj(1721, "nitro_atom", {
        "settings#6194": shell.settings([*(wire(a) for a in atoms),
                                         *(wire(transport, i) for i in range(len(TRANSPORT_PORTS))),
                                         wire(note_proxy)]),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "fft_order#6567": v("Byte", 0),
        "nitro_inputs#15756": v("ObjectList", shell.owned(*inputs)),
        "nitro_outputs#15757": v("ObjectList", shell.owned(note_port("note_out", 0, output=True),
                                                         shell.nitro_port("display", 1, 4, output=True))),
        "code_storage#10421": v("ByteArray", [0, *binaries["atek303_seq"]]),
        "is_code_storage_binary_ast#14616": v("Bool", True),
        "use_code_path#11360": v("Bool", False), "code_path#11357": v("String", ""),
    })
    output_proxy = note_output_proxy([wire(dsp, 0)])
    seed_drawing = drawing_model("SEED_NUMBER", "seed_number.sksl", [wire(dsp, 1)])

    ref_of = {spec[2]: ref(atom) for spec, atom in zip(PARAMETERS, atoms)}
    shell.PARAMETERS = PARAMETERS
    trigger_ref, face_ref, seed_ref = ref(trigger), ref(face_drawing), ref(seed_drawing)

    def face(it):
        # The button first and the drawing over it, as polarity layers its hit targets: clicks pass
        # through the drawing to the button.
        button = obj(1880, "trigger_panel_item", {
            "layout_settings#6226": v("Object", grid_layout(it["x"], it["y"], it["w"], it["h"])),
            "is_visible#6309": v("Bool", True), "is_enabled#6310": v("Bool", True),
            "tooltip_text#6867": v("String", FACE_TOOLTIP), "data_model#6220": trigger_ref,
            "title#6241": v("String", ""), "style#6694": v("Byte", it.get("style", 0)),
        })
        return [button, shell.drawing_item(face_ref, it["x"], it["y"], it["w"], it["h"])]

    def seed_field(it):
        # The native field underneath (drag, scroll, type) and the whole number drawn over it.
        field = shell.number_field(ref_of["PATTERN_SEED"], PARAMETERS[0][5], it["x"], it["y"], it["w"], it["h"],
                                   color=it.get("color", 1), style=it.get("style", shell.FIELD_TEXT))
        return [field, shell.drawing_item(seed_ref, it["x"], it["y"], it["w"], it["h"])]

    panel = shell.main_panel(layout, ref_of, None, None, {}, custom={"face": face, "seed": seed_field})

    identity = project["identity"]
    tags = project["presentation"]["tags"]
    body = obj(151, "device_contents", {
        "proxy_in_ports#177": v("ObjectList", shell.owned(audio_proxy, note_proxy)),
        # The trigger and its core come before Seed, and Seed before the engine that reads it.
        "child_components#173": v("ObjectList", shell.owned(transport, trigger, roller, *atoms, dsp, face_drawing,
                                                             seed_drawing)),
        "panels#6213": v("ObjectList", shell.owned(panel)),
        "proxy_out_ports#178": v("ObjectList", shell.owned(output_proxy)),
        "device_UUID#385": v("Uuid", identity["uuid"]), "device_name#386": v("String", project["name"]),
        "description#2057": v("String", project["presentation"]["description"]),
        "creator#387": v("String", identity["creator"]), "category#390": v("String", identity["category"]),
        "suggest_for_note_input#4846": v("Bool", True), "suggest_for_audio_input#4847": v("Bool", False),
        "settings#6194": v("NullObject"), "fft_order#6566": v("Byte", 0),
        "analysis_fft_order#11047": v("Byte", 11), "analysis_fft_fall_speed#11110": v("Byte", 1),
        # Bitwig keeps a copy of the device inside each project: bump "revision" in bitwig-project.json
        # on every change, and delete and insert the device again to see it (2026-12-21).
        "device_revision#13647": v("Byte", project["revision"]), "sleep_level_threshold#1977": v("Double", -96.0),
        "sleep_level_timeout#1978": v("Double", 0.05),
        # A generator plays with no notes coming in: it must not sleep.
        "prevent_sleep#14608": v("Bool", True),
        "comment#388": v("String", ""), "keywords#389": v("String", tags),
        "device_type#391": v("Byte", 1), "has_been_modified#392": v("Bool", True),
        "color_tint#13354": v("Color", [0.0, 0.0, 0.0, 0.0]),
    })
    object_ids = {id(item): index for index, item in enumerate(iter_owned_objects(body), 1)}
    for wrapper, key, target in bindings:
        wrapper[key] = object_ids[id(target)]

    revision = hashlib.sha1(f"{identity['uuid']}/{project['version']}/{project['revision']}".encode("utf-8")).hexdigest()
    return {
        "header": {"format_version": 3, "serialization_format": 2, "document_version": 207,
                   "object_offset": 0, "resources_offset": 0, "flags": 0},
        "metadata": metadata(project, revision), "body": body,
        "meta_nonce": "0" * 32, "body_nonce": "0" * 32,
    }
