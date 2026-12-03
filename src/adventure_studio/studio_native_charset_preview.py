"""Report whether an imported native font can render the Studio's text catalog."""
from collections.abc import Mapping
from dataclasses import dataclass

from .localization import LanguageCatalog, charset_plan
from .scumm_native_charset import NativeCharset


@dataclass(frozen=True)
class GlyphCoverageRow:
    character: str
    required_slot: int
    declared_slot: int | None
    status: str


def preview_catalog_charset(catalog: LanguageCatalog, charset: NativeCharset,
                            mapping: Mapping[str, int] | None = None) -> tuple[GlyphCoverageRow, ...]:
    """Do not infer a Unicode identity from an arbitrary CHAR glyph shape."""
    plan = charset_plan(catalog)
    mapping = {} if mapping is None else mapping
    characters = {c for line in catalog.lines for _, text in line.translations for c in text}
    rows = []
    for character in sorted(characters, key=plan.byte_for):
        slot = plan.byte_for(character)
        declared = ord(character) if 32 <= ord(character) <= 126 else mapping.get(character)
        glyph = charset.glyphs[slot] if slot < len(charset.glyphs) else None
        if declared is None:
            status = "Zuordnung fehlt"
        elif type(declared) is not int or declared != slot:
            status = "Slot stimmt nicht"
        elif glyph is None:
            status = "Glyph fehlt"
        elif character != " " and not any(glyph.pixels):
            status = "Glyph leer"
        else:
            status = "vorhanden"
        rows.append(GlyphCoverageRow(character, slot, declared, status))
    return tuple(rows)


def render_charset_contact_sheet(charset: NativeCharset, slots=None, *, columns: int = 12):
    """Render indexed glyph shapes; preview shades aren't the in-game palette."""
    from PIL import Image, ImageDraw

    slots = tuple(range(len(charset.glyphs))) if slots is None else tuple(slots)
    if type(columns) is not int or not 1 <= columns <= 16:
        raise ValueError("Die Vorschau benötigt 1 bis 16 Spalten.")
    if (not slots or len(slots) > len(charset.glyphs)
            or any(type(slot) is not int or not 0 <= slot < len(charset.glyphs) for slot in slots)
            or len(slots) != len(set(slots))):
        raise ValueError("Ungültige Glyphenauswahl für die CHAR-Vorschau.")

    columns = min(columns, len(slots))
    rows = (len(slots) + columns - 1) // columns
    width, height = 72, 72
    sheet = Image.new("RGB", (columns * width, rows * height), (19, 26, 30))
    labels = ImageDraw.Draw(sheet)
    for i, slot in enumerate(slots):
        x, y = (i % columns) * width, (i // columns) * height
        glyph = charset.glyphs[slot]
        labels.rectangle((x, y, x + width - 1, y + height - 1), outline=(55, 66, 73))
        labels.text((x + 5, y + 4), f"{slot:02X}", fill=(155, 175, 184))
        if glyph is None:
            labels.text((x + 29, y + 41), "-", fill=(92, 107, 114))
            continue
        labeled = Image.new("RGBA", (glyph.width, glyph.height))
        labeled.putdata([(0, 0, 0, 0) if index == 0 else
                         (221, 231, 234, 255) if index == 1 else
                         (max(79, 205 - 8 * index), max(94, 213 - 8 * index), 164, 255)
                         for index in glyph.pixels])
        scale = min(3, 58 / glyph.width, 47 / glyph.height)
        w, h = max(1, round(glyph.width * scale)), max(1, round(glyph.height * scale))
        enlarged = labeled.resize((w, h), Image.Resampling.NEAREST)
        sheet.paste(enlarged, (x + (width - w) // 2, y + 20 + (48 - h) // 2), enlarged)
    return sheet
