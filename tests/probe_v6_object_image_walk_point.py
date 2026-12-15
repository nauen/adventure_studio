"""Measure distinct native walk points for two images of the same room object."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_station_probe import PANELS, _click, run
from adventure_studio.scumm_walk_target import WALK_TO_OBJECT_KIND
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_walk_targets import actor_walk_controls
from replay_station_v6_balanced_scene_pause import OPEN

ROOM, PANEL = "Service", "StatusPanel"


def fixture(folder):
    _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
    doc = parse_document(raw)
    room, = (r for r in doc.rooms if r.name == ROOM)
    obj, = (h for h in room.hotspots if h.id == PANEL)
    image = obj.image_state(1)
    for state in (2, 3, 4):
        obj = obj.with_image_state(state, image)
    room = replace(room, hotspots=tuple(obj if h.id == PANEL else h for h in room.hotspots))
    raw = canonical_json(replace(doc, rooms=tuple(room if r.name == ROOM else r for r in doc.rooms)))
    raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", WALK_TO_OBJECT_KIND,
                               "SpeakerTechnician", None, PANEL, None)
    return append_sequence_step(raw, ROOM, PANEL, "Open", "Objektzustand setzen",
                                None, None, PANEL, 4)


def image_walk_points(room, *args, **kwargs):
    source = scummc_room_source(room, *args, **kwargs)
    if room.name == ROOM:
        for stem, x, y in ((PANEL, -8, 60), (PANEL + ".state04", 140, 60)):
            old = f'{{ 0, 0, "{stem}.bmp"'
            new = f'{{ {x}, {y}, "{stem}.bmp"'
            source, count = re.subn(re.escape(old), lambda _: new, source)
            assert count == 1, (stem, count)
    return source


def observe(output, process):
    _, use, wait = actor_walk_controls(output, process)
    original = wait("actor-before-native-object-walk", tech=32, robot=288)
    use(PANELS["status"][2])
    a = wait("native-walk-to-image-one-point", tech=48, robot=288)
    _click(*OPEN)
    _click(*PANELS["status"][2])
    time.sleep(.55)
    use(PANELS["status"][2])
    b = wait("native-walk-to-image-four-point", tech=196, robot=288)
    assert b["technician"] - a["technician"] >= 120
    return {"start": original, "image_one": a, "image_four": b}


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    raw = fixture(output / "fixture")
    with patch("adventure_studio.scumm_assets.scummc_room_source", side_effect=image_walk_points):
        archive = export_native_project(raw, Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]),
                                        output / "game.zip")
    game = output / "linked"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    report = run(game, output/"proof", game/"project.json", service_check_only=True,
                 engine_debug=True, service_observer=observe)
    assert report["service_check_passed"]
    (output / "object-image-walk-points.json").write_text(json.dumps({
        **report["service_observation"], "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")
