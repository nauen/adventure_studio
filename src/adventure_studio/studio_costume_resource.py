"""Export a classic costume for reuse without linking an entire game."""

from io import BytesIO
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .scumm_assets import _indexed_bmp
from .scumm_costume import write_costume_sources
from .scumm_costume_view import costume_pictures
from .scumm_project import parse_document
from .scumm_toolchain import _tool


def costume_resource_zip(raw: str, costume_name: str, scummc_directory: Path,
                         *, header_prefix: str | None = None, runner=subprocess.run) -> bytes:
    """Return original cost output, its matching palette, and optional cost header.

    The standalone file uses the costume's saved palette. A linked game can pack
    several costumes into different room slots, so their palettes aren't mixed.
    """
    costume = next((c for c in parse_document(raw).costumes if c.name == costume_name), None)
    if costume is None:
        raise ValueError("Bitte ein vorhandenes Kostüm auswählen.")
    if header_prefix is not None and not re.fullmatch(r"(?:[A-Za-z_][A-Za-z_0-9]*)?", header_prefix):
        raise ValueError("Das Präfix muss mit einem Buchstaben oder Unterstrich beginnen und darf Ziffern enthalten.")
    compiler = _tool(Path(scummc_directory), "cost")
    from .scumm_costume_sound import costume_uses_sound_marks
    if costume_uses_sound_marks(costume):
        from .scumm_costume_sound_profile import verify_classic_costume_sound_compiler
        verify_classic_costume_sound_compiler(compiler, runner)
    with TemporaryDirectory(prefix="studio-costume-") as work:
        staging = Path(work)
        source, _ = write_costume_sources(costume, staging)
        target = staging / f"{costume.name}.cost"
        header = staging / f"{costume.name}.h"
        args = [str(compiler), "-o", str(target), "-I", str(staging)]
        if header_prefix is not None:
            args.extend(("-header", str(header), "-prefix", header_prefix))
        runner([*args, str(source)], check=True)
        resource = target.read_bytes()
        if not costume_pictures(resource):
            raise ValueError("Das native Kostüm enthält keine Bilder.")
        entries = {target.name: resource,
                   f"{costume.name}-Palette.bmp": _indexed_bmp(1, 1, bytes(1), costume.palette)}
        if header_prefix is not None:
            entries[header.name] = header.read_bytes()
    result = BytesIO()
    with ZipFile(result, "w", ZIP_DEFLATED) as archive:
        for name, payload in sorted(entries.items()):
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, payload)
    return result.getvalue()
