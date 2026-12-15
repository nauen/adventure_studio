"""Measure distinct native walk points for two images of the same room object."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_station_probe import PANELS, _click, run
from adventure_studio.scumm_walk_target import WALK_TO_OBJECT_KIND
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from adventure_studio.scumm_binary import parse_chunks, _descendants
from check_v6_named_native_inspection import extract
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_walk_targets import actor_walk_controls
from replay_station_v6_balanced_scene_pause import OPEN

ROOM, PANEL = "Service", "StatusPanel"


def fixture(folder):
    story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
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
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Objektzustand setzen",
                               None, None, PANEL, 4)
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Open", PANEL, 2)
    return story, append_sequence_step(raw, ROOM, PANEL, "Open", "Objektzustand setzen",
                                      None, None, PANEL, 2)


def read_walk_points(game):
    binary = bytes(byte ^ 0x69 for byte in (game / "tentacle.001").read_bytes())
    chunks = list(_descendants(parse_chunks(binary)))
    obj, = (c for c in chunks if c.tag == "OBCD" and any(
        binary[name.offset+8:name.end].split(b"\0", 1)[0] == b"Alarm quittieren"
        for name in c.find("OBNA")))
    cdhd, = obj.find("CDHD")
    obj_id = binary[cdhd.offset+8:cdhd.offset+10]
    img, = (header for c in chunks if c.tag == "OBIM"
            for header in c.find("IMHD")
            if binary[header.offset+8:header.offset+10] == obj_id)
    start = img.offset + 8 + 16
    count = int.from_bytes(binary[start:start+2], "little")
    assert count == 4 and img.end == start + 2 + count*4
    return [[int.from_bytes(binary[start+2+i*4+n:start+4+i*4+n], "little", signed=True)
             for n in (0, 2)] for i in range(count)]

def observe(output, process):
    _, use, wait = actor_walk_controls(output, process)
    original = wait("actor-before-native-object-walk", tech=32, robot=288)
    _click(*OPEN)
    _click(*PANELS["status"][2])
    time.sleep(.55)
    use(PANELS["status"][2])
    a = wait("native-walk-to-image-two-point", tech=48, robot=288)
    _click(*OPEN)
    _click(*PANELS["status"][2])
    time.sleep(.55)
    use(PANELS["status"][2])
    b = wait("native-walk-to-image-four-point", tech=196, robot=288)
    assert b["technician"] - a["technician"] >= 120
    return {"start": original, "image_two": a, "image_four": b}


if __name__ == "__main__":
    browser, output = map(Path, sys.argv[1:])
    output.mkdir(parents=True, exist_ok=True)
    archive = browser / "430.zip"
    assert archive.read_bytes() == (browser / "1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    points = read_walk_points(game)
    assert points == [[0, 0], [-8, 60], [0, 0], [140, 60]], points
    report = run(game, output/"proof", game/"project.json", service_check_only=True,
                 engine_debug=True, service_observer=observe)
    assert report["service_check_passed"]
    ends = run(game, output/"endings", game/"project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"]
    assert ends["native_checkpoint_unchanged"]
    (output / "object-image-walk-points.json").write_text(json.dumps({
        **report["service_observation"], "native_offsets": points,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")
