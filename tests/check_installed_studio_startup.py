"""Load a built Studio wheel from a clean working directory; no publishing."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def check_http_entrypoint(packages, empty, env):
    address = ("127.0.0.1", 7860)
    try:
        # Don't mistake an already running developer's server for this wheel.
        with socket.create_connection(address, timeout=.2):
            raise RuntimeError("Port 7860 is in use; close the other Studio before the installed launch check.")
    except ConnectionRefusedError:
        pass
    module = (
        "import runpy,sys; sys.path.insert(0,sys.argv[1]); "
        'runpy.run_module("adventure_studio.studio_gradio",run_name="__main__")'
    )
    opener = build_opener(ProxyHandler({}))
    with (empty / "installed-start.log").open("w+") as log:
        proc = subprocess.Popen([sys.executable, "-I", "-c", module, str(packages)], cwd=empty,
                                env={**env, "CODESPACES": "false", "BROWSER": "true"},
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            until = time.monotonic() + 30
            while proc.poll() is None and time.monotonic() < until:
                try:
                    with opener.open("http://127.0.0.1:7860/config", timeout=1) as response:
                        config = json.load(response)
                    break
                except (URLError, TimeoutError):
                    time.sleep(.2)
            else:
                log.seek(0)
                raise RuntimeError(f"Installed Studio HTTP startup failed:\n{log.read()}")
            controls = {item.get("props", {}).get("elem_id") for item in config["components"]}
            assert {"studio-project-file", "studio-project-save", "native-game-export-button"} <= controls
            print("Installed Studio served its normal authoring controls via the module entry point.")
        finally:
            proc.terminate()
            try:
                proc.wait(7)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def run(wheel: Path, reference: Path | None = None, *, serve=False) -> None:
    with TemporaryDirectory(prefix="studio-wheel-smoke-") as work:
        root = Path(work)
        packages, empty = root / "installed", root / "empty"
        packages.mkdir()
        empty.mkdir()
        # The smoke check also accepts a caller-supplied wheel. Restrict its
        # extraction to the isolated package directory.
        with ZipFile(wheel) as archive:
            for name in archive.namelist():
                if not (packages / name).resolve().is_relative_to(packages):
                    raise ValueError(f"Unexpected wheel path: {name}")
            archive.extractall(packages)
        script = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from adventure_studio.studio_gradio import EXAMPLE, make_app, __file__ as source
root = Path(sys.argv[1])
assert root in Path(source).resolve().parents
assert root in EXAMPLE.resolve().parents
app = make_app()
assert any(x.get("props", {}).get("elem_id") == "studio-project-file"
           for x in app.config["components"])
print("Packaged Studio started and can open a Studio project.")
if len(sys.argv) > 2:
    reference = Path(sys.argv[2])
    load, = [f for f in app.fns.values()
             if [getattr(field, "elem_id", None) for field in f.inputs] ==
                ["studio-project-file", "native-scal-slot"]]
    save, = [f for f in app.fns.values()
             if [getattr(field, "elem_id", None) for field in f.outputs] ==
                ["studio-project-download"]]
    opened = load.fn(str(reference), load.inputs[1].value)
    assert len(opened) == len(load.outputs)
    assert "Gemeinsames Studio-Projekt geladen" in opened
    values = {block._id: value for block, value in zip(load.outputs, opened)}
    saved = save.fn(*(values[field._id] for field in save.inputs))
    assert reference.read_bytes() == Path(saved).read_bytes()
    print("The installed Studio's actual open/save callbacks return the existing project byte for byte.")
"""
        env = {**os.environ, "GRADIO_ANALYTICS_ENABLED": "false", "TMPDIR": str(root)}
        args = [sys.executable, "-I", "-c", script, str(packages)]
        if reference is not None:
            args.append(str(reference.resolve()))
        subprocess.run(args, cwd=empty, env=env, check=True, timeout=90)
        if serve:
            check_http_entrypoint(packages, empty, env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("reference", type=Path, nargs="?")
    parser.add_argument("--serve", action="store_true", help="Also launch the installed module and check its loopback HTTP configuration.")
    args = parser.parse_args()
    run(args.wheel.resolve(), args.reference, serve=args.serve)
