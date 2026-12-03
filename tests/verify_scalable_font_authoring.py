"""Verify the true Studio conversion pipeline with a selected scalable font."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from adventure_studio.scumm_native_charset import parse_scummc_charset
from adventure_studio.studio_font_conversion import prepare_scalable_font


def run(font, compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    catalog = json.dumps({"format_version": 1, "source_language": "de", "languages": ["de"],
                          "lines": [{"id": "test.label", "translations": {"de": "Größer, Öffnen und Ändern."}}]},
                         ensure_ascii=False)
    prepared = prepare_scalable_font(font, compiler, catalog)
    named = dict(prepared.assignment.special_mapping)
    parsed = parse_scummc_charset(prepared.assignment.char_bytes)
    assert set(named) == {"Ä", "Ö", "ß", "ö"}
    for number in named.values():
        glyph = parsed.glyphs[number]
        assert glyph is not None and any(glyph.pixels)
    (output / "author-selected.char").write_bytes(prepared.assignment.char_bytes)
    (output / "author-selected.bmp").write_bytes(prepared.scumm_bitmap)
    (output / "glyph-map.json").write_text(json.dumps(named, ensure_ascii=False, indent=2) + "\n")
    report = {"passed": True, "scope": "conversion with original compiler, no frontend or gameplay",
              "font_sha256": prepared.font_sha256, "charset_sha256": sha256(prepared.assignment.char_bytes).hexdigest(),
              "catalog_sha256": prepared.catalog_sha256, "extended_glyphs": named}
    (output / "native-font-conversion.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    run(*(Path(path) for path in sys.argv[1:]))
