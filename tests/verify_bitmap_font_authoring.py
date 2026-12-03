"""Verify the pinned writer converts artist-drawn pixels at exact slot offsets."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from adventure_studio.studio_bitmap_font_conversion import prepare_bitmap_font
from test_studio_bitmap_charset import bordered_sheet


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    source = bordered_sheet()
    (output / "source.bmp").write_bytes(source)
    plans = []
    for base in (33, 128, 254):
        checked = prepare_bitmap_font(source, base, compiler)
        path = output / f"slot-{base}.char"
        path.write_bytes(checked.char_bytes)
        assert [glyph.slot for glyph in checked.plan.glyphs] == [base, base + 1]
        plans.append({"starting_slot": base, "charset_sha256": sha256(checked.char_bytes).hexdigest(),
                      "glyphs": [glyph.__dict__ for glyph in checked.plan.glyphs]})
    report = {"passed": True, "scope": "exact BMP conversion, no gameplay or editor claim", "offsets": plans}
    (output / "native-bitmap-font-conversion.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
