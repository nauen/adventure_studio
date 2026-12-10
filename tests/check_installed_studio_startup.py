"""Load a built Studio wheel from a clean working directory; no publishing."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def run(wheel: Path, reference: Path | None = None) -> None:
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


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
