#!/usr/bin/env python3
"""Compile Atek Resonator's Nitro as the effect (fx_device = true) and write Atek Resonator FX.
The sources are the instrument's (../atek-resonator); only the FX BUILD FLAG line changes.

Uses the tools of polarity's bitwig-devices-blueprint (set up as in Bitwig-Mods/CLAUDE.md).
    python build.py            # build and copy into Bitwig-Mods/build/devices (the Patchbay test folder)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BLUEPRINT = REPO / "terceros/bitwig-devices-blueprint"
sys.path[:0] = [str(BLUEPRINT), str(BLUEPRINT / "scripts"), str(HERE), str(HERE.parent)]

import compiler_profiles  # noqa: E402
import project_contracts  # noqa: E402
from devices.common.document_graph import run  # noqa: E402
from document import document  # noqa: E402

INPUTS = BLUEPRINT / "local/host-tools/linux-x86_64-bitwig-6.1.7/compiler-inputs.json"
TEST_FOLDER = REPO / "build/devices"


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--no-install", action="store_true", help="do not copy into the Patchbay test folder")
    args = cli.parse_args()
    project = project_contracts.load(HERE / "bitwig-project.json")
    inputs, profile = compiler_profiles.validate_inputs(INPUTS)
    compiler_profiles.require_target(profile, project["target"])
    codec, _ = compiler_profiles.document_parser(inputs, profile)
    output = (HERE / project["output"]["path"]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="atek-resonator-fx-", dir=output.parent) as temporary:
        staging = Path(temporary)
        binaries = []
        for nitro in project["sources"]["nitro"]:        # the resonator, then the output mixer
            source_path = (HERE / nitro).resolve()
            text = source_path.read_text(encoding="utf-8")
            flag = "    bool fx_device = false;"
            if flag in text:
                assert text.count(flag) == 1
                source_path = staging / source_path.name
                source_path.write_text(text.replace(flag, "    bool fx_device = true; "), encoding="utf-8")
            compiled = staging / (Path(nitro).stem + ".nitrobin")
            compiler_profiles.compile_source(source_path, compiled, INPUTS)
            binaries.append(compiled.read_bytes())
        source = staging / "device.json"
        source.write_text(json.dumps(document(project, *binaries), ensure_ascii=False), encoding="utf-8")
        candidate = staging / output.name
        run([str(codec), "from-json", str(source), str(candidate)])
        run([str(codec), "roundtrip", str(candidate)])
        candidate.replace(output)

    print(f"{hashlib.sha256(output.read_bytes()).hexdigest()}  {output}")
    if not args.no_install:
        TEST_FOLDER.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output, TEST_FOLDER / output.name)
        print(f"Installed in {TEST_FOLDER}; restart Bitwig from Patchbay to load it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
