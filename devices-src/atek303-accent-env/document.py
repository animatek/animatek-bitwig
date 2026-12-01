"""Build the native Grid document around the compiled envelope."""

from __future__ import annotations

import hashlib
import re
from collections import Counter

from devices.common.document_graph import iter_owned_objects
from devices.common.panel_helpers import connection, grid_layout, obj, value as v

SIGNAL_COLOR = 998
AUDIO_ICON_COLOR = 3
LOGIC_COLOR = 2
ENVELOPE_COLOR = 4
ACCENT_COLOR = 1
# The editor orders its presets by size. Bitwig serializes Small, Normal and Large as 1, 0 and 2.
GRID_KNOB_SIZES = {1: 1, 2: 0, 3: 2}
PARAMETERS = (
    ("dec", "Attack", "ATTACK", "attack_ms", 0.0, "Linear attack in milliseconds, from 0 to 500."),
    ("dec", "Decay", "DECAY", "decay", 0.4, "Normal decay to 10%: 200 ms to 2.5 s."),
    ("dec", "Accent", "ACCENT", "accent", 0.5, "Level of the accent sweep."),
)
PARAMETER_UNITS = {"ATTACK": (0, "ms")}
PRECORD_TOOLTIP = "Gate with the note gates (pre-cord). Off: use the Gate jack."
JACKS = {
    "AUDIO_IN": ("Audio In", SIGNAL_COLOR, "Audio In: stereo signal to shape with the envelope."),
    "GATE": ("Gate", LOGIC_COLOR, "Gate: trigger the envelope on a rising edge at 0.5."),
    "ACCENT_CV": ("Accent CV", LOGIC_COLOR, "Accent CV: a high signal at the gate edge triggers an accent."),
    "AUDIO_OUT": ("Audio Out", SIGNAL_COLOR, "Audio Out: stereo input multiplied by Env."),
    "ENVELOPE": ("Envelope", ENVELOPE_COLOR, "Env: filter envelope plus accent sweep, as in Open303: 1 on normal notes, up to 1.44 on a full accent."),
    "ACCENT_OUT": ("Accent Out", ACCENT_COLOR, "Accent Out: accent sweep only. Silent on unaccented notes."),
}


def editor_jacks():
    return {
        identifier: {"title": name, "color": AUDIO_ICON_COLOR if color == SIGNAL_COLOR else color}
        for identifier, (name, color, _) in JACKS.items()
    }


def validate_layout(layout):
    def integer(value, minimum, maximum):
        return type(value) is int and minimum <= value <= maximum

    panel = layout.get("panel", {})
    if not all(integer(panel.get(key), 10, 255) for key in ("width", "height")):
        raise ValueError("El ancho y el alto del módulo deben estar entre 10 y 255.")
    sections = layout.get("sections", [])
    if len(sections) != 1 or sections[0].get("id") != "main":
        raise ValueError("El módulo necesita un panel principal.")
    items = sections[0]["items"]
    for item in items:
        kind = item["type"]
        if kind not in {"label", "knob", "jack", "icon", "drawing", "modsource"}:
            raise ValueError(f"Elemento de panel desconocido: {kind}")
        if not all(integer(item.get(key), 0, 32767) for key in ("x", "y")) or not all(
            integer(item.get(key), 2, 32767) for key in ("w", "h")
        ):
            raise ValueError("Posiciones y tamaños deben ser números enteros válidos.")
        if "color" in item and not integer(item["color"], 0, 7):
            raise ValueError("El color debe estar entre 0 y 7.")
        if kind == "knob" and not integer(item.get("size", 1), min(GRID_KNOB_SIZES), max(GRID_KNOB_SIZES)):
            raise ValueError("Tamaño de knob desconocido.")
        if kind == "icon" and not re.fullmatch(r"(?:device/)?[\w.+-]+", item.get("icon", "")):
            raise ValueError("Elige un icono de Bitwig.")
    if Counter(item.get("port") for item in items if item["type"] == "jack") != Counter(JACKS.keys()):
        raise ValueError("El panel debe tener un conector de cada entrada y salida.")
    if Counter(item.get("param") for item in items if item["type"] == "knob") != Counter(p[2] for p in PARAMETERS):
        raise ValueError("El panel debe tener un knob para Attack, Decay y Accent.")
    if any(sum(item["type"] == kind for item in items) != 1 for kind in ("drawing", "modsource")):
        raise ValueError("El panel debe tener una gráfica y una flecha de modulación.")


def owned(*objects):
    return [{"Object": item} for item in objects]


def settings(*links):
    desktop = obj(17, "desktop_settings", {
        "x#17": v("Int16", 0), "y#18": v("Int16", 0),
        "color#19": v("Color", [0.5, 0.5, 0.5, 1.0]),
    })
    return v("Object", obj(236, "component_settings", {
        "desktop_settings#612": v("Object", desktop),
        "inport_connections#614": v("ObjectList", list(links)),
        "is_polyphonic#615": v("Bool", True),
    }))


def input_jack(name, identifier, color):
    return obj(2002, "audio_destination_atom", {
        "settings#6194": settings(),
        "channel_count#607": v("Byte", 6), "oversampling#608": v("Byte", 0),
        "port_color#10378": v("Int16", color), "name#7123": v("String", name),
        "preset_identifier#7124": v("String", identifier), "default_value#7234": v("Double", 0.0),
        "colorize_from_source#10380": v("Bool", False),
    })


def output_jack(name, identifier, color, link):
    return obj(2000, "audio_source_atom", {
        "settings#6194": settings(link),
        "channel_count#607": v("Byte", 6), "oversampling#608": v("Byte", 0),
        "port_color#10378": v("Int16", color), "name#3639": v("String", name),
        "preset_identifier#3640": v("String", identifier),
    })


def control(name, identifier, default, *, maximum=1.0, unit=1):
    value_type = obj(123, "decimal_value_type", {
        "min#292": v("Double", 0.0), "max#293": v("Double", maximum),
        "default_value#891": v("Double", default), "domain#294": v("Byte", 0),
        "engine_domain#295": v("Byte", 0), "value_origin#3014": v("Byte", 3),
        "pixel_step_size#1988": v("Double", -1.0), "unit#296": v("Byte", unit),
        "parameter_smoothing#4433": v("Bool", True), "allow_automation_curves#4434": v("Bool", True),
    })
    return obj(289, "decimal_value_atom", {
        "settings#6194": settings(),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "preset_identifier#701": v("String", identifier), "name#374": v("String", name),
        "short_name#821": v("String", name), "value_type#702": v("Object", value_type),
        "allow_automation#7489": v("Bool", True), "allow_modulation#7490": v("Bool", True),
        "value#712": v("Double", default),
    })


def gate_switch(default=True):
    """The pre-cord switch, as Bitwig's own AD stores it: a boolean preset value called GATE."""
    value_type = obj(198, "boolean_value_type", {
        "icon_name#4755": v("String", ""), "default_value#6957": v("Bool", default),
    })
    return obj(87, "boolean_value_atom", {
        "settings#6194": settings(), "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "preset_identifier#701": v("String", "GATE"), "name#374": v("String", "Gate pre-cord"),
        "short_name#821": v("String", "Gate pre-cord"), "should_inherit_name#10561": v("Bool", False),
        "modulations_to_ignore#3826": v("String", ""), "value_type#702": v("Object", value_type),
        "allow_automation#7489": v("Bool", True), "allow_modulation#7490": v("Bool", True),
        "value#210": v("Bool", default),
    })


def note_gate(amount_control):
    """The voice's note gate inside a Grid module: a device input proxy on GATE_IN
    (one of Bitwig's four pre-cords: GATE_IN, PITCH_IN, PHASE_IN, VELOCITY_IN)."""
    return obj(3300, "device_input_proxy_atom", {
        "settings#6194": settings(), "channel_count#607": v("Byte", 6), "oversampling#608": v("Byte", 0),
        "device_source_ID#9794": v("String", "GATE_IN"), "is_note_proxy#10295": v("Bool", False),
        "is_int_proxy#13501": v("Bool", False), "amount_control#10555": amount_control,
    })


def port_info(spec):
    field_types = {
        "name#8557": "String", "channel_count#8559": "Byte", "index#8560": "Byte",
        "kind#8561": "Byte", "is_input#8562": "Bool", "is_double_precision#10071": "Bool",
        "event_size#8565": "Byte", "event_type#8566": "String",
    }
    return obj(2428, "nitro_port_info", {
        **{field: v(field_type, spec[field]) for field, field_type in field_types.items()},
        "desc#8558": v("String", ""), "is_compressed_mask#8563": v("Int32", 16777215),
        "is_compressable#8564": v("Bool", False),
    })


def panel_fields(x, y, width, height):
    return {
        "layout_settings#6226": v("Object", grid_layout(x, y, width, height)),
        "is_visible#6309": v("Bool", True), "is_enabled#6310": v("Bool", True),
    }


def label(item, fields):
    return obj(1683, "label_panel_item", {
        **fields, "text#6219": v("String", item.get("text", "")),
        "color#6520": v("Int16", item.get("color", 6)), "horizontal_alignment#6400": v("Byte", 1),
        "vertical_alignment#6401": v("Byte", 1),
    })


def jack_item(binding, fields, tooltip):
    return obj(2001, "port_panel_item", {
        **fields, "data_model#6220": binding,
        "attribute_id#11012": v("Byte", 255), "title#6241": v("String", ""),
        "tooltip_text#6867": v("String", tooltip), "related_attenuator#10547": v("NullObject"),
    })


def icon(item, fields, switch=None):
    name = item["icon"].removeprefix("device/").removesuffix(".svg")
    tooltip = item.get("tooltip", "")
    if tooltip in JACKS:
        tooltip = JACKS[tooltip][2]
    if switch is not None:
        # The Gate icon is the pre-cord switch, like the one beside the gate of Bitwig's AD.
        return obj(1702, "toggle_button_panel_item", {
            **fields, "data_model#6220": switch, "title#6241": v("String", ""),
            "tooltip_text#6867": v("String", PRECORD_TOOLTIP), "icon_name#6239": v("String", f"{name}.svg"),
            "style#6240": v("Byte", 2), "label_style#6267": v("Byte", 1), "invert_value#6552": v("Bool", False),
            "is_selected#6719": v("Bool", False), "color#7527": v("Int16", item.get("color", 6)),
            "font#7530": v("Byte", 0),
        })
    return obj(1719, "image_panel_item", {
        **fields, "filename#6258": v("String", f"{name}.svg"),
        "color#6521": v("Int16", item.get("color", 6)), "tooltip_text#6867": v("String", tooltip),
    })


def knob(binding, item, fields, title, tooltip):
    size = item.get("size", 1)
    return obj(1687, "knob_panel_item", {
        **fields, "data_model#6220": binding,
        "attribute_id#11012": v("Byte", 255), "title#6241": v("String", item.get("title", title)),
        "tooltip_text#6867": v("String", tooltip),
        "knob_size#6223": v("Byte", GRID_KNOB_SIZES[size]), "knob_style#7055": v("Byte", 3 if size == 1 else 2),
        "pie_color#7057": v("Byte", item.get("color", ENVELOPE_COLOR)), "show_value_popup#10569": v("Bool", True),
    })


def make_document(project, payload, ports, shader, layout, *, precord=True):
    references = []

    def reference(target):
        wrapper = v("ObjectRef", 0)
        references.append((wrapper, target))
        return wrapper

    def wire(target, port=0):
        link = connection(port=port)
        link["Object"]["fields"]["source_component#248"] = reference(target)
        return link

    panel_items = layout["sections"][0]["items"]
    port_colors = {item["port"]: item["color"] for item in panel_items if item["type"] == "jack" and "color" in item}
    jacks = {}
    for identifier in ("GATE", "ACCENT_CV", "AUDIO_IN"):
        name, color, _ = JACKS[identifier]
        jacks[identifier] = input_jack(name, identifier, port_colors.get(identifier, color))
    gate, accent_cv, audio_in = (jacks[key] for key in ("GATE", "ACCENT_CV", "AUDIO_IN"))
    controls = {
        identifier: control(name, identifier, default, **({"maximum": 500.0, "unit": 0} if identifier == "ATTACK" else {}))
        for _, name, identifier, _, default, _ in PARAMETERS
    }
    decay, accent, attack = (controls[key] for key in ("DECAY", "ACCENT", "ATTACK"))
    switch = gate_switch() if precord else None
    precord_gate = note_gate(reference(switch)) if precord else None
    extra_wires = (wire(precord_gate), wire(switch)) if precord else ()
    core = obj(1721, "nitro_atom", {
        "settings#6194": settings(wire(gate), wire(accent_cv), wire(decay), wire(accent), wire(audio_in), wire(attack),
                                  *extra_wires),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "code_path#11357": v("String", ""), "code_storage#10421": v("ByteArray", [0, *payload]),
        "is_code_storage_binary_ast#14616": v("Bool", True), "use_code_path#11360": v("Bool", False),
        "fft_order#6567": v("Byte", 0), "nitro_properties#9972": v("ObjectList", []),
        "nitro_inputs#15756": v("ObjectList", owned(*(port_info(spec) for spec in ports[True]))),
        "nitro_outputs#15757": v("ObjectList", owned(*(port_info(spec) for spec in ports[False]))),
    })
    for identifier, port in (("ENVELOPE", 0), ("AUDIO_OUT", 2), ("ACCENT_OUT", 3)):
        name, color, _ = JACKS[identifier]
        jacks[identifier] = output_jack(name, identifier, port_colors.get(identifier, color), wire(core, port))
    envelope_out, audio_out, accent_out = (jacks[key] for key in ("ENVELOPE", "AUDIO_OUT", "ACCENT_OUT"))
    modulation = obj(766, "modulation_source_atom", {
        "settings#6194": settings(wire(core, 4)),
        "channel_count#607": v("Byte", 0), "oversampling#608": v("Byte", 0),
        "name#374": v("String", "Envelope"), "preset_identifier#701": v("String", "ENVELOPE_MAPPING"),
    })
    display = obj(5512, "", {
        "settings#6194": settings(wire(core, 1), *(connection() for _ in range(8))),
        "channel_count#607": v("Byte", 0), "name#374": v("String", ""),
        "prevent_parent_from_sleeping#11002": v("Bool", False),
        "preset_identifier#701": v("String", "ENVELOPE_DISPLAY"), "#16316": v("WideString", shader),
    })
    knob_details = {identifier: (name, tooltip) for _, name, identifier, _, _, tooltip in PARAMETERS}

    def panel_item(item):
        fields = panel_fields(item["x"], item["y"], item["w"], item["h"])
        match item["type"]:
            case "label":
                return label(item, fields)
            case "icon":
                is_gate = precord and item.get("tooltip") == "GATE"
                return icon(item, fields, reference(switch) if is_gate else None)
            case "knob":
                identifier = item["param"]
                return knob(reference(controls[identifier]), item, fields, *knob_details[identifier])
            case "jack":
                identifier = item["port"]
                return jack_item(reference(jacks[identifier]), fields, JACKS[identifier][2])
            case "modsource":
                return obj(1717, "mapping_source_panel_item", {
                    **fields, "data_model#6220": reference(modulation),
                    "tooltip_text#6867": v("String", "Map the envelope to a parameter."),
                })
            case "drawing":
                return obj(5517, "", {**fields, "data_model#6220": reference(display)})

    items = owned(*(panel_item(item) for item in panel_items))
    panel_root = obj(1681, "grid_panel_item", {
        "items#6221": v("ObjectList", items), "border_style#6228": v("Byte", 1),
        "brightness#6245": v("Byte", 0), "title#6242": v("String", project["name"]),
        "show_title#6243": v("Bool", False), "title_color#6522": v("Int16", SIGNAL_COLOR),
    })
    panel = obj(1680, "panel", {
        "name#6211": v("String", "Main"), "root_item#6212": v("Object", panel_root),
        "width#6232": v("Byte", layout["panel"]["width"]), "height#6233": v("Byte", layout["panel"]["height"]),
        "expressions#6277": v("ObjectList", []),
    })
    identity = project["identity"]
    revision = project["revision"]
    name = project["name"]
    description = project["presentation"]["description"]
    tags = project["presentation"]["tags"]
    body = obj(1904, "generic_module", {
        "settings#6194": v("NullObject"),
        "child_components#173": v("ObjectList", owned(
            gate, accent_cv, decay, accent, audio_in, attack,
            *((switch, precord_gate) if precord else ()),
            core, envelope_out, audio_out, accent_out, modulation, display,
        )),
        "panels#6213": v("ObjectList", owned(panel)), "proxy_in_ports#177": v("ObjectList", []),
        "proxy_out_ports#178": v("ObjectList", []), "fft_order#6566": v("Byte", 0),
        "analysis_fft_order#11047": v("Byte", 11), "analysis_fft_fall_speed#11110": v("Byte", 1),
        "device_revision#13647": v("Byte", revision), "device_UUID#6369": v("Uuid", identity["uuid"]),
        "device_name#6370": v("String", name), "description#6371": v("String", description),
        "creator#6372": v("String", identity["creator"]), "keywords#6374": v("String", tags),
        "category#6375": v("String", identity["category"]), "has_been_modified#6376": v("Bool", True),
        "accent_color#9796": v("Byte", 0), "sort_order#10243": v("Byte", 0),
    })
    object_ids = {id(item): index for index, item in enumerate(iter_owned_objects(body), 1)}
    for wrapper, target in references:
        wrapper["value"] = object_ids[id(target)]

    metadata = {
        "application_version_name": v("String", project["target"]["bitwigVersion"]),
        "creator": v("String", identity["creator"]), "device_category": v("String", identity["category"]),
        "device_description": v("String", description), "device_id": v("String", f"module:{identity['uuid']}"),
        "device_name": v("String", name), "device_uuid": v("Uuid", identity["uuid"]),
        "revision_id": v("String", hashlib.sha1(f"{identity['uuid']}/{project['version']}".encode()).hexdigest()),
        "revision_no": v("Int32", revision), "sort_order": v("Byte", 0),
        "tags": v("String", tags), "type": v("String", "application/bitwig-module"),
    }
    return {
        "header": {"format_version": 3, "serialization_format": 2, "document_version": 202,
                   "object_offset": 0, "resources_offset": 0, "flags": 0},
        "metadata": {**obj(4, "meta", metadata), "wide_names": [False] * len(metadata)},
        "body": body, "meta_nonce": "0" * 32, "body_nonce": "0" * 32,
    }
