#!/usr/bin/env python3
"""Rebuild Polarity's Agent Bridge mod (Windows-only release) for Bitwig 6.1.7 on Linux.

Bitwig obfuscates each platform's jar separately. For 6.1.7 the Windows and Linux names match
except for (a) the three-letter methods ending in "_", whose second letter is two places further
in a-z A-Z on Linux (aH_ -> aJ_, az_ -> aB_), and (b) one class, Windows eUP = Linux eVc. Patchbay
has no Windows -> Linux remap for 6.1.7, so the release is "not available" here. This script:
  1. copies the mod's sources from the Patchbay Launcher install and applies those renames,
  2. compiles them against a compile jar made from the local bitwig.jar (modkit compile-jar),
  3. runs modkit finish (checks the hook against the real jar),
  4. writes mod.json for linux, helper.jar and a fresh uses.tsv (Patchbay's tools/mod_uses.py),
  5. backs up the installed mod to build/agent-bridge-linux/original-windows and installs.
Nothing of Bitwig or of the mod enters Git: everything is read from the local installs and
written under build/ (ignored) and into Patchbay's install.
    python tools/agent_bridge_linux.py [--no-install]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LAUNCHER = Path.home() / ".local/share/PatchbayLauncher"
BITWIG = Path.home() / "Bitwig-Studio-6.1.7/opt/bitwig-studio"
WORK = REPO / "build/agent-bridge-linux"
ALPHA = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
CLASS_RENAMES = {"eUP": "eVc"}   # Windows -> Linux, 6.1.7


def shifted(name: str) -> str:
    return name[0] + ALPHA[ALPHA.index(name[1]) + 2] + "_"


def run(*command: str | Path) -> None:
    subprocess.run([str(c) for c in command], check=True)


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--no-install", action="store_true", help="build only, under build/agent-bridge-linux/mod")
    args = cli.parse_args()

    version = (LAUNCHER / "current.txt").read_text().strip()
    install = LAUNCHER / f"installs/BML-{version}-linux"
    kit = install / "modkit"
    installed = install / "mods/agent-bridge"
    backup = WORK / "original-windows"
    if json.loads((installed / "mod.json").read_text())["built_against"]["platform"] == "windows":
        shutil.rmtree(backup, ignore_errors=True)
        shutil.copytree(installed, backup)
    if not backup.is_dir():
        raise SystemExit("No Windows release to build from: reinstall Agent Bridge in Patchbay Launcher.")

    src, classes, out = WORK / "src", WORK / "classes", WORK / "mod"
    for folder in (src, classes, out):
        shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(backup / "src", src)
    calls = 0
    for java in src.rglob("*.java"):
        text = java.read_text(encoding="utf-8")
        text, n = re.subn(r"(\.|::)([a-z][A-Za-z])_\b", lambda m: m.group(1) + shifted(m.group(2) + "_"), text)
        calls += n
        for old, new in CLASS_RENAMES.items():
            text = re.sub(rf"\b{old}\b", new, text)
        java.write_text(text, encoding="utf-8")
    print(f"renamed {calls} method uses; classes {CLASS_RENAMES}")

    compile_jar = REPO / "build/mods/bitwig-6.1.7-compile.jar"
    java = BITWIG / "lib/jre/bin/java"
    if not compile_jar.is_file():
        compile_jar.parent.mkdir(parents=True, exist_ok=True)
        run(java, "-jar", kit / "bml-modkit.jar", "compile-jar", BITWIG / "bin/bitwig.jar", compile_jar)
    classes.mkdir(parents=True)
    classpath = f"{compile_jar}:{BITWIG / 'bin/libs.jar'}:{kit / 'bml-api.jar'}"
    run("javac", "--release", "21", "-proc:none", "-encoding", "UTF-8", "-nowarn", "-cp", classpath,
        "-d", classes, *sorted(src.rglob("*.java")))
    run(java, "-jar", kit / "bml-modkit.jar", "finish", classes, WORK / "hooks.json",
        BITWIG / "bin/bitwig.jar", BITWIG / "bin/libs.jar")

    out.mkdir()
    for item in ("client", "README.md", "build.json"):
        source = backup / item
        (shutil.copytree if source.is_dir() else shutil.copy2)(source, out / item)
    shutil.rmtree(out / "client/__pycache__", ignore_errors=True)
    run("jar", "--create", "--file", out / "helper.jar", "-C", classes, ".")
    manifest = json.loads((backup / "mod.json").read_text())
    manifest["built_against"]["platform"] = "linux"
    for target in manifest["targets"].values():
        for key in ("descriptor", "owner", "class"):
            if key in target:
                for old, new in CLASS_RENAMES.items():
                    target[key] = re.sub(rf"\bL?{old}\b", lambda m: m.group(0).replace(old, new), target[key])
    (out / "mod.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    uses = subprocess.run(["python3", REPO / "terceros/Patchbay/tools/mod_uses.py", "list", out / "helper.jar",
                           BITWIG / "bin/bitwig.jar"], check=True, capture_output=True, text=True).stdout
    (out / "uses.tsv").write_text(uses, encoding="utf-8")
    print(f"built {out}")

    if not args.no_install:
        for name in ("helper.jar", "mod.json", "uses.tsv"):
            shutil.copy2(out / name, installed / name)
        print(f"installed into {installed}; tick Project: Agent Bridge in Patchbay and Load")


if __name__ == "__main__":
    main()
