"""Convert indexed artist glyph sheets through the native ScummC char executable."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from .scumm_native_charset import parse_scummc_charset
from .studio_bitmap_charset import BitmapCharsetPlan, canonical_scumm_charset_bitmap, _indexed


@dataclass(frozen=True)
class PreparedBitmapFont:
    source_sha256: str
    plan: BitmapCharsetPlan
    char_bytes: bytes
    canonical_bitmap: bytes


def prepare_bitmap_font(source: bytes, base_slot: int, char_tool: Path, *,
                        runner=subprocess.run) -> PreparedBitmapFont:
    """Return checked native bytes, without assigning anything to the project.

    A sheet may intentionally contain only a few slots. Full-ASCII validation
    belongs to assigning a complete game font, not to ScummC conversion.
    """
    plan, canonical = canonical_scumm_charset_bitmap(source, base_slot)
    tool = Path(char_tool).resolve()
    if not tool.is_file():
        raise ValueError("Das gebaute ScummC-Werkzeug char fehlt.")
    with TemporaryDirectory(prefix="studio-bitmap-font-") as work:
        bitmap = Path(work) / "indexed.bmp"
        output = Path(work) / "indexed.char"
        bitmap.write_bytes(canonical)
        runner([str(tool), "-ibmp", str(bitmap), "-ibmp-base", str(plan.base_slot),
                "-ochar", str(output)], check=True)
        if not output.is_file():
            raise ValueError("ScummC hat keine CHAR-Datei erzeugt.")
        native = output.read_bytes()
    actual = parse_scummc_charset(native)
    slots = tuple(i for i, glyph in enumerate(actual.glyphs) if glyph is not None)
    if slots != tuple(glyph.slot for glyph in plan.glyphs):
        raise ValueError("Die Slots im erzeugten CHAR stimmen nicht mit der BMP-Vorschau überein.")
    _, _, _, _, pixels = _indexed(canonical)
    for expected in plan.glyphs:
        glyph = actual.glyphs[expected.slot]
        if (glyph.width, glyph.height) != (expected.width, expected.height):
            raise ValueError(f"Die Maße von Slot {expected.slot} wurden geändert.")
        crop = b"".join(row[expected.x:expected.x + expected.width]
                        for row in pixels[expected.y:expected.y + expected.height])
        if glyph.pixels != crop:
            raise ValueError(f"Die Pixel von Slot {expected.slot} wurden geändert.")
    return PreparedBitmapFont(sha256(source).hexdigest(), plan, native, canonical)
