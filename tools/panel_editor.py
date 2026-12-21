#!/usr/bin/env python3
"""Panel editor for our Bitwig devices and Grid modules.

Serves tools/panel_editor.html on http://127.0.0.1:4310 (this machine only) and edits the
device's layout.json. "Save & build" writes layout.json and runs the device's build.py, which
copies the result into the Patchbay test folder; then restart Bitwig from Patchbay.

    tools/panel_editor.py                       # ATEK303 (devices-src/atek303)
    tools/panel_editor.py devices-src/other     # another device with layout.json + document.py

Run it with the blueprint's Python (the device's document.py imports the blueprint helpers):
    terceros/bitwig-devices-blueprint/.venv/bin/python tools/panel_editor.py
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from urllib.parse import parse_qs, unquote, urlsplit

REPO = Path(__file__).resolve().parents[1]
BLUEPRINT = REPO / "terceros/bitwig-devices-blueprint"
PORT = 4310
# Bitwig's own icons (SVG files of the installation), shown in the editor's icon picker.
ICONS = Path.home() / "Bitwig-Studio-6.1.7/opt/bitwig-studio/resources/icons"


def icon_names() -> list[str]:
    """Preview paths for the native panel icons Bitwig resolves from device/."""
    return sorted(str(p.relative_to(ICONS).with_suffix("")) for p in (ICONS / "device").glob("*.svg"))


def load_panel(workspace: Path):
    """Read parameter metadata and any Grid-specific panel validation."""
    sys.path[:0] = [str(BLUEPRINT), str(BLUEPRINT / "scripts"), str(workspace), str(workspace.parent)]
    spec = spec_from_file_location("panel_document", workspace / "document.py")
    document = module_from_spec(spec)
    spec.loader.exec_module(document)
    units = getattr(document, "PARAMETER_UNITS", {})
    out = []
    for spec in document.PARAMETERS:
        kind, title, ident, _port, default, tooltip = spec[:6]
        entry = {"id": ident, "title": title, "kind": kind, "tooltip": tooltip}
        if kind == "idx":
            entry["choices"] = [c.split("|")[0] for c in default]
            entry["default"] = spec[6] if len(spec) > 6 else 0
        else:
            entry["default"] = default
        if ident in units:
            entry["unit"] = units[ident][1]
        out.append(entry)
    metadata = {"device": workspace.name, "params": out}
    if hasattr(document, "editor_jacks"):
        project = json.loads((workspace / "bitwig-project.json").read_text(encoding="utf-8"))
        metadata.update(device=project["name"], grid=True, jacks=document.editor_jacks())
    return metadata, getattr(document, "validate_layout", None)


def make_handler(workspace: Path, metadata: dict, validate=None):
    layout_file = workspace / "layout.json"
    page = Path(__file__).with_name("panel_editor.html")
    save_lock = Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code: int, body: bytes, kind: str = "application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self.send(200, page.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/layout":
                self.send(200, layout_file.read_bytes())
            elif self.path == "/api/icons":
                self.send(200, json.dumps(icon_names()).encode())
            elif self.path.startswith("/icon/"):
                name = unquote(self.path[len("/icon/"):])
                if "/" not in name:
                    name = f"device/{name}"
                path = (ICONS / f"{name.removesuffix('.svg')}.svg").resolve()
                if ICONS.resolve() in path.parents and path.is_file():
                    self.send(200, path.read_bytes(), "image/svg+xml")
                else:
                    self.send(404, b'{"error": "no such icon"}')
            elif self.path == "/api/params":
                self.send(200, json.dumps(metadata).encode())
            else:
                self.send(404, b'{"error": "not found"}')

        def same_origin(self) -> bool:
            """Only the editor's own page may save: the Host must be this server (no DNS rebinding),
            an Origin, if sent, must be it too, and the body must be declared JSON, which a page of
            another origin cannot send without a CORS preflight this server never answers."""
            port = self.server.server_port
            local = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if self.headers.get("Host") not in local:
                return False
            origin = self.headers.get("Origin")
            if origin is not None and origin not in {f"http://{h}" for h in local}:
                return False
            if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
                return False
            return self.headers.get("Content-Type", "").split(";")[0].strip() == "application/json"

        def do_POST(self):
            path = urlsplit(self.path)
            if path.path != "/api/save":
                return self.send(404, b'{"error": "not found"}')
            if not self.same_origin():
                return self.send(403, b'{"error": "solo desde el propio editor"}')
            try:
                length = int(self.headers.get("Content-Length", 0))
                layout = json.loads(self.rfile.read(length))
                if not isinstance(layout.get("sections"), list) or not isinstance(layout.get("panel"), dict):
                    raise ValueError("El panel y sus secciones deben estar definidos.")
                if validate is not None:
                    validate(layout)
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                return self.send(400, json.dumps({"error": str(exc)}).encode())
            with save_lock:
                with NamedTemporaryFile("w", dir=workspace, prefix=".layout-", encoding="utf-8", delete=False) as staged:
                    staged.write(json.dumps(layout, indent=2, ensure_ascii=False) + "\n")
                Path(staged.name).replace(layout_file)
                result = {"saved": str(layout_file)}
                if parse_qs(path.query).get("build") == ["1"]:
                    try:
                        done = subprocess.run([sys.executable, str(workspace / "build.py")], cwd=workspace,
                                              capture_output=True, text=True, timeout=120)
                        result.update(build_ok=done.returncode == 0, build_output=(done.stdout + done.stderr)[-3000:])
                    except (OSError, subprocess.TimeoutExpired) as exc:
                        result.update(build_ok=False, build_output=str(exc))
            self.send(200, json.dumps(result).encode())

    return Handler


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("workspace", type=Path, nargs="?", default=Path("devices-src/atek303"))
    cli.add_argument("--port", type=int, default=PORT)
    cli.add_argument("--no-browser", action="store_true")
    args = cli.parse_args()
    workspace = (REPO / args.workspace).resolve()
    if not (workspace / "layout.json").is_file():
        print(f"No layout.json in {workspace}", file=sys.stderr)
        return 1
    metadata, validate = load_panel(workspace)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(workspace, metadata, validate))
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Panel editor for {workspace.name}: {url}  (Ctrl+C to stop)", flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
