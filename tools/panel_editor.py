#!/usr/bin/env python3
"""Panel editor for our Bitwig devices and Grid modules.

Serves tools/panel_editor.html on http://127.0.0.1:4310 (this machine only) and edits the
device's layout.json. Every folder of devices-src/ with a layout.json and a document.py is offered
in the editor's device menu; the one given on the command line opens first. "Save & build" writes layout.json and runs the device's build.py, which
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
    # One module name per device, so two documents never share an entry in sys.modules.
    module_name = "panel_document_" + "".join(c if c.isalnum() else "_" for c in workspace.name)
    spec = spec_from_file_location(module_name, workspace / "document.py")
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


def find_devices() -> dict[str, Path]:
    """The editable devices: folders of devices-src/ with a layout.json and a document.py."""
    root = REPO / "devices-src"
    return {d.name: d for d in sorted(root.iterdir())
            if (d / "layout.json").is_file() and (d / "document.py").is_file()}


class Devices:
    """The devices on offer, each loaded (document.py imported) the first time it is asked for."""

    def __init__(self, first: Path):
        self.paths = find_devices()
        self.paths.setdefault(first.name, first)
        self.first = first.name
        self.loaded: dict[str, tuple[dict, object]] = {}
        self.lock = Lock()

    def menu(self) -> list[dict]:
        names = []
        for ident, path in self.paths.items():
            try:
                name = json.loads((path / "bitwig-project.json").read_text(encoding="utf-8"))["name"]
            except (OSError, ValueError, KeyError):
                name = ident
            names.append({"id": ident, "name": name})
        return names

    def get(self, ident: str | None):
        """(workspace, metadata, validate) for a device id from the menu; KeyError for any other."""
        ident = ident or self.first
        workspace = self.paths[ident]
        with self.lock:
            if ident not in self.loaded:
                self.loaded[ident] = load_panel(workspace)
        metadata, validate = self.loaded[ident]
        return workspace, metadata, validate


def make_handler(devices: Devices):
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

        def device(self, path):
            """The device named by ?device= (the first one without it), or None after a 404 or 500."""
            ident = parse_qs(path.query).get("device", [None])[0]
            try:
                return devices.get(ident)
            except KeyError:
                self.send(404, json.dumps({"error": f"no such device: {ident}"}).encode())
            except Exception as exc:   # a document.py that does not import: say so in the editor
                self.send(500, json.dumps({"error": f"{ident}: document.py: {exc}"}).encode())
            return None

        def do_GET(self):
            path = urlsplit(self.path)
            if path.path in ("/", "/index.html"):
                self.send(200, page.read_bytes(), "text/html; charset=utf-8")
            elif path.path == "/api/devices":
                self.send(200, json.dumps({"devices": devices.menu(), "first": devices.first}).encode())
            elif path.path == "/api/layout":
                found = self.device(path)
                if found:
                    self.send(200, (found[0] / "layout.json").read_bytes())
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
            elif path.path == "/api/params":
                found = self.device(path)
                if found:
                    self.send(200, json.dumps(found[1]).encode())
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
            found = self.device(path)
            if not found:
                return
            workspace, _metadata, validate = found
            layout_file = workspace / "layout.json"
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
    devices = Devices(workspace)
    devices.get(None)   # the first device's document.py fails here, not in the browser
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(devices))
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
