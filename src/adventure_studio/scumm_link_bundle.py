"""Portable, inert snapshot of the exact inputs to a successful ScummC link."""
from hashlib import file_digest
import json
from pathlib import Path
import re
import shutil
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

LINK_BUNDLE_NAME = "linker-eingaben.zip"
MANIFEST = "linker-manifest.json"
_SAFE_OBJECT = re.compile(r"[A-Za-z][A-Za-z0-9_]*\.roobj", re.ASCII)


def _sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _member(filename):
    entry = ZipInfo(filename, date_time=(1980, 1, 1, 0, 0, 0))
    entry.compress_type = ZIP_DEFLATED
    entry.external_attr = 0o644 << 16
    return entry


def write_link_bundle(destination, linker, options, inputs, outputs):
    """Archive only successful link inputs; never write runnable code or private paths."""
    inputs = tuple(Path(path) for path in inputs)
    if not inputs or any(not _SAFE_OBJECT.fullmatch(path.name) or not path.is_file()
                         or path.is_symlink() for path in inputs):
        raise ValueError("Das Linkerpaket benötigt gültige kompilierte Spielobjekte.")
    if len({path.name.casefold() for path in inputs}) != len(inputs):
        raise ValueError("Kompilierte Spielobjekte brauchen eindeutige Dateinamen.")
    output_paths = tuple(Path(path) for path in outputs)
    if ({p.name for p in output_paths} not in
            ({"tentacle.000", "tentacle.001"}, {"tentacle.000", "tentacle.001", "tentacle.sou"})):
        raise ValueError("Das Linkerpaket benötigt das gerade verlinkte Spiel.")
    paths = [f"objekte/{p.name}" for p in inputs]
    manifest = {
        "format_version": 1,
        "scumm_version": 6,
        "linker_name": "sld",
        "linker_sha256": _sha(Path(linker)),
        "arguments": ["-o", "tentacle", *options, *paths],
        "inputs": [{"file": name, "sha256": _sha(path)} for name, path in zip(paths, inputs, strict=True)],
        "output_sha256": {path.name: _sha(path) for path in output_paths},
    }
    readme = (
        "Adventure Studio: tatsächliche Eingaben für ScummC sld.\n"
        "Das Spiel-ZIP bleibt separat direkt spielbar. Dieses Paket reproduziert nur den Linkschritt,\n"
        "nicht die Übersetzung aus den ursprünglichen Studio-Projektdaten.\n\n"
        "Zum Nachbauen das Linkerpaket in ein neues Verzeichnis entpacken und dieselbe sld-Version verwenden.\n"
        "Argumente und Reihenfolge stehen in linker-manifest.json. Die SHA-256-Prüfsummen\n"
        "prüfen die Eingaben, die verwendete Linkerdatei und das erwartete Ergebnis.\n"
        "Das Paket enthält absichtlich weder den Linker noch ausführbare Skripte.\n"
    )
    with ZipFile(destination, "w") as archive:
        archive.writestr(_member("README.txt"), readme.encode())
        archive.writestr(_member(MANIFEST), (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode())
        for name, path in zip(paths, inputs, strict=True):
            with path.open("rb") as source, archive.open(_member(name), "w") as member:
                shutil.copyfileobj(source, member)
