#!/usr/bin/env python3
"""Build the ATEK303 Accent Env Grid module with Bitwig 6.1.7's toolchain."""

from __future__ import annotations

import argparse
import hashlib
import json
import uuid
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BLUEPRINT = REPO / "terceros/bitwig-devices-blueprint"
sys.path[:0] = [str(BLUEPRINT), str(BLUEPRINT / "scripts"), str(HERE)]

import compiler_profiles  # noqa: E402
from devices.common.document_graph import run  # noqa: E402
from devices.common.hybrid_controls import compiled_ports  # noqa: E402
from document import make_document, validate_layout  # noqa: E402

INPUTS = BLUEPRINT / "local/host-tools/linux-x86_64-bitwig-6.1.7/compiler-inputs.json"


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, help="override the Patchbay test output path")
    cli.add_argument("--lab", action="store_true",
                     help="build a separate Lab module (own UUID and file) to try new parts without touching projects")
    args = cli.parse_args()
    project = json.loads((HERE / "bitwig-project.json").read_text(encoding="utf-8"))
    if args.lab:
        project["name"] += " Lab"
        project["identity"]["uuid"] = str(uuid.uuid5(uuid.UUID(project["identity"]["uuid"]), "precord-lab"))
        project["output"]["path"] = project["output"]["path"].replace(".bwmodule", " Lab.bwmodule")
    inputs, profile = compiler_profiles.validate_inputs(INPUTS)
    compiler_profiles.require_target(profile, project["target"])
    codec, _ = compiler_profiles.document_parser(inputs, profile)
    output = (args.output or REPO / project["output"]["path"]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    source, = project["sources"]["nitro"]
    shader_source, = project["sources"]["sksl"]
    shader = (HERE / shader_source).read_text(encoding="utf-8")
    layout = json.loads((HERE / "layout.json").read_text(encoding="utf-8"))
    validate_layout(layout)
    with TemporaryDirectory(prefix=".accent-env-", dir=output.parent) as temporary:
        staging = Path(temporary)
        compiled = staging / "accent_env.nitrobin"
        compiler_profiles.compile_source(HERE / source, compiled, INPUTS)
        payload = compiled.read_bytes()
        _, ports = compiled_ports(compiler_profiles.unpack_ast(payload, profile), grid_abi=True)
        document = staging / "module.json"
        document.write_text(json.dumps(make_document(project, payload, ports, shader, layout, precord=True)), encoding="utf-8")
        candidate = staging / output.name
        run([str(codec), "from-json", str(document), str(candidate)])
        run([str(codec), "roundtrip", str(candidate)])
        candidate.replace(output)

    print(f"{hashlib.sha256(output.read_bytes()).hexdigest()}  {output}")


if __name__ == "__main__":
    main()
