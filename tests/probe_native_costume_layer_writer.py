"""Compile the Studio writer's real two-layer COST source with pinned ScummC."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_costume import CostumeLayerTrack, write_costume_sources
from adventure_studio.scumm_costume_tracks import costume_animation_slots, read_costume_tracks
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from test_native_costume_layer_writer import primitive_costume


def run(tool, output):
    before = primitive_costume()
    walk, gesture = before.animations
    body, = walk.directions
    overlay = CostumeLayerTrack("signalArm", ("Fist", "Signal"), False)
    start = replace(walk, directions=(replace(body, layers=(overlay,)),))
    hide = replace(gesture, directions=(replace(gesture.directions[0], commands=(),
                   layers=(CostumeLayerTrack("signalArm", ("HIDE",), False),)),))
    authored = replace(before, layer_order=("signalArm", "body"), animations=(start, hide))
    doc = GameDocument("layered", (scrolling_fixture(), destination_fixture()), costumes=(authored,))
    raw = canonical_json(doc)
    output.mkdir(parents=True, exist_ok=True)
    (output / "project.json").write_text(raw)
    source, _ = write_costume_sources(parse_document(raw).costumes[0], output)
    target = output / "Pilot.cost"
    subprocess.run([str(tool), "-o", str(target), "-I", str(output), str(source)],
                   check=True, timeout=30)
    native = target.read_bytes()
    assert costume_animation_slots(native) == (34, 98)
    first, overlay = read_costume_tracks(native, 34)
    assert (first.limb, first.commands, first.loop) == (1, (0,), True)
    assert (overlay.limb, overlay.commands, overlay.loop) == (0, (0, 1), False)
    hidden, = read_costume_tracks(native, 98)
    assert (hidden.limb, hidden.commands) == (0, (0x79,))
    (output / "native-costume-layer-writer.json").write_text(json.dumps({
        "passed": True, "cost_sha256": sha256(native).hexdigest(),
        "native_limb_order": [first.limb, overlay.limb], "hide_only": hidden.limb,
    }, indent=2) + "\n")

if __name__ == "__main__":
    run(*map(Path,sys.argv[1:]))
