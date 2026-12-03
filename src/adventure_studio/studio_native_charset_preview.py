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
