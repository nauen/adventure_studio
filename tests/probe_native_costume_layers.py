"""Compile a two-layer source and verify the same preview used by Studio."""

import json
from pathlib import Path
import sys

from adventure_studio.scumm_costume_tracks import costume_animation_slots, preview_costume_step, read_costume_tracks
from adventure_studio.scumm_costume_view import costume_pictures
from costume_multilayer_fixture import compile_multilayer_fixture

def run(tool, output):
    initial = compile_multilayer_fixture(tool, output).read_bytes()
    stand, walk, show = (12 * 4 + 2, 8 * 4 + 2, 24 * 4 + 2)
    assert set((stand, walk, show)) <= set(costume_animation_slots(initial))
    standing = read_costume_tracks(initial, stand)
    assert len(standing) == 2 and sorted(len(t.commands) for t in standing) == [1, 2]
    walking = read_costume_tracks(initial, walk)
    showing = read_costume_tracks(initial, show)
    assert any(t.commands == (0x79,) for t in walking)
    assert any(t.commands == (0x7A,) for t in showing)

    palette = [(0, 0, 0)] * 256
    palette[17:19] = [(253, 115, 18), (62, 208, 220)]
    record = []
    for step, expected in enumerate((15, 9)):
        image, anchor = preview_costume_step(initial, palette, stand, step)
        assert image.size == (8, 8) and anchor == (-4, -4), (image.size, anchor)
        cyan = sum(rgb == (62, 208, 220, 255) for rgb in image.getdata())
        assert cyan == expected, (cyan, expected)
        image.save(output / f"step-{step+1}.png")
        record.append({"step": step+1, "overlay_pixels": cyan, "anchor": anchor})
    (output / "native-costume-layers.json").write_text(json.dumps({
        "passed": True, "pictures": costume_pictures(initial), "frames": record,
        "hide_show_are_native": True,
    }, indent=2) + "\n")

if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
