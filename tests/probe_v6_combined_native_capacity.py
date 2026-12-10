"""Both independently verified large native tables coexist in one normal build."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from probe_v6_linker_array_capacity import fixture as array_fixture
from probe_v6_linker_inventory_capacity import witness
from station_inventory_capacity_acceptance import ITEMS, KIND, PANEL, ROOM, fixture as inventory_fixture


def combined():
    story, raw = inventory_fixture()
    array_doc = parse_document(array_fixture()[1])
    doc = parse_document(raw)
    room = next(room for room in doc.rooms if room.name == ROOM)
    roof = room.pixels[4 * room.geometry.room_width + 104]
    raw = canonical_json(replace(doc, state_lists=array_doc.state_lists, state_grids=array_doc.state_grids))
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", KIND, None, None, ITEMS[-1], None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Raumfarbe setzen",
                               None, None, None, roof, subtitle="#d6af44")
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Open", "var:cell:CapacityList52:1", 52,
                                 second_target="var:grid:CapacityGrid50:1:1", second_value=-50)
    return story, raw


def both_witness(output, proc):
    def screen():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    sample = (400,192)
    expected = (214,175,68)
    assert not close_rgb(screen().getpixel(sample), expected, 10)
    _click(232, 534)
    time.sleep(.2)
    _click(*PANELS["status"][2])
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
    limit = time.monotonic() + 8
    while not close_rgb(screen().getpixel(sample), expected, 10):
        assert time.monotonic() < limit, "Last list and table values not observed"
        time.sleep(.15)
    screen().save(output / "list-and-grid.png")
    result = witness(output, proc, sample=(616,520), prior_after_pickup=(245,100,60))
    return {**result, "last_list_and_grid_read": True}


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = combined()
    bundle = output / "combined.zip"
    export_native_project(raw, compiler, bundle, story_raw=story)
    game = output / "game"
    game.mkdir()
    with ZipFile(bundle) as z:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(z.read(name))
    data = bytes(v ^ 0x69 for v in (game / "tentacle.000").read_bytes())
    chunk, = (c for c in parse_chunks(data) if c.tag == "MAXS")
    arrays = int.from_bytes(data[chunk.offset + 16:chunk.offset + 18], "little")
    inventory = int.from_bytes(data[chunk.offset + 24:chunk.offset + 26], "little")
    assert arrays >= 126 and inventory == 24
    seen = play_station(game, output / "native", game / "project.json",
                        service_check_only=True, service_observer=both_witness)
    assert seen["service_check_passed"] and all(seen["service_observation"].values())
    (output / "combined-native-capacity.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "array_table": arrays, "inventory_table": inventory,
        "archive_sha256": sha256(bundle.read_bytes()).hexdigest(), **seen["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
