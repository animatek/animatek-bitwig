#!/usr/bin/env python3
"""Build Grid: Module Search and install it in the active Patchbay (enabled).

  python3 mods/grid-module-search/build.py            build + install
  python3 mods/grid-module-search/build.py --no-install

Kit build: javac against the 6.1.7 compile jar, `bml-modkit finish`, then mod.json plus one hook
per @Hook and the `opens` list (same rules as Patchbay's tools/build_mod.py, kit_manifest).
"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
repo = here.parent.parent
bitwig = Path(os.environ.get("BITWIG_ROOT", Path.home() / "Bitwig-Studio-6.1.7/opt/bitwig-studio"))
launcher = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "PatchbayLauncher"
install = launcher / "installs" / f"BML-{(launcher / 'current.txt').read_text().strip()}-linux"
kit = install / "modkit"
java = bitwig / "lib/jre/bin/java"
stock, libs = bitwig / "bin/bitwig.jar", bitwig / "bin/libs.jar"
framework = install / "mods/action-menu-composition-framework/helper.jar"
out = repo / "build/mods/grid-module-search"
classes = repo / "build/mods/grid-module-search-classes"
compile_jar = repo / "build/mods/bitwig-6.1.7-compile.jar"
mod_id = "grid-module-search"

def run(*a):
    p = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"failed: {a[0]}\n{p.stdout}{p.stderr}")
    return p.stdout

if not compile_jar.exists():
    run(java, "-jar", kit / "bml-modkit.jar", "compile-jar", stock, compile_jar)
shutil.rmtree(classes, ignore_errors=True); classes.mkdir(parents=True)
shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
srcs = sorted(str(p) for p in (here / "src").rglob("*.java"))
run("javac", "--release", "21", "-proc:none", "-encoding", "UTF-8", "-nowarn",
    "-cp", ":".join(map(str, [compile_jar, libs, kit / "bml-api.jar", framework])), "-d", classes, *srcs)
hooks_json = repo / "build/mods/grid-module-search-hooks.json"
print(run(java, "-jar", kit / "bml-modkit.jar", "finish", classes, hooks_json, stock, libs, framework).strip())
found = json.loads(hooks_json.read_text())

m = json.loads((here / "mod.json").read_text())
targets = m.setdefault("targets", {})
by_physical = {}
def target_id(phys):
    key = json.dumps(phys, sort_keys=True)
    if key not in by_physical:
        base = phys["class"] if phys["kind"] == "class" else f"{phys['owner']}.{phys['name']}"
        base = re.sub(r"[^A-Za-z0-9_.-]", "", base.replace("/", ".").replace("$", "_"))
        tid, n = base, 2
        while tid in targets:
            tid, n = f"{base}-{n}", n + 1
        targets[tid] = phys; by_physical[key] = tid
    return by_physical[key]
hooks = []
for h in found["hooks"]:
    o = {"id": h["id"], "target": target_id(h["target"]), "transform": h["transform"]}
    for k in ("returns",):
        if k in h: o[k] = h[k]
    if "match" in h:
        mt = h["match"]
        o["match"] = {"opcode": mt["opcode"], "target": target_id(mt["target"]), "occurrence": mt["occurrence"]} if "target" in mt else mt
    o["bridge"] = h["bridge"]
    hooks.append(o)
if hooks:
    m["hooks"] = hooks
    m["helper"] = {"jar": "helper.jar", "class": found["hook_classes"][0]}
if found.get("access"):
    m["opens"] = sorted({target_id(a) for a in found["access"]})
order = ["manifest_version", "mod", "built_against", "requires", "helper", "targets", "hooks", "opens"]
m = {**{k: m[k] for k in order if k in m}, **{k: v for k, v in m.items() if k not in order}}
(out / "mod.json").write_text(json.dumps(m, indent=2) + "\n")
run("jar", "--create", "--file", out / "helper.jar", "-C", classes, ".")
for f in (here / "package").iterdir():
    shutil.copy2(f, out / f.name)
shutil.copy2(here / "README.md", out / "README.md")
print(out)

if "--no-install" not in sys.argv:
    dest = install / "mods" / mod_id
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(out, dest)
    enabled = Path.home() / ".config/bml/enabled-mods.properties"
    text = enabled.read_text()
    if f"mod.{mod_id}=" not in text:
        enabled.write_text(text.rstrip("\n") + f"\nmod.{mod_id}=true\n")
    print("installed", dest)
