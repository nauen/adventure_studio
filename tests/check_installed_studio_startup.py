"""Load a built Studio wheel from a clean working directory; no publishing."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def run(wheel: Path) -> None:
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
"""
        env = {**os.environ, "GRADIO_ANALYTICS_ENABLED": "false"}
        subprocess.run([sys.executable, "-I", "-c", script, str(packages)], cwd=empty, env=env,
                       check=True, timeout=90)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
