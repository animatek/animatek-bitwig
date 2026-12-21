"""The Atek Resonator FX device document: Atek Resonator's own document with fx=True (an audio
effect whose input excites the resonator) and this folder's panel."""
from __future__ import annotations

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("atek_resonator_document", HERE.parent / "atek-resonator/document.py")
_resonator = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_resonator)


def document(project, binary, mix_binary):
    return _resonator.document(project, binary, mix_binary, fx=True, layout_path=HERE / "layout.json")


# The panel editor (tools/panel_editor.py) reads the parameters from here: the instrument's, plus
# Strum, Frequency and Mix, as the effect is built.
PARAMETERS = _resonator.PARAMETERS + _resonator.FX_PARAMETERS

validate_layout = _resonator.validate_layout
