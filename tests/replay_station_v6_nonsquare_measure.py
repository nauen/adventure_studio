"""Small supplemental native test for different width and height in Station 7."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import ROOM_POSITION_VALUE_KIND, canonical_json, parse_document
from adventure_studio.scumm_station_probe import run
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_selected_sequence_step
from gradio_browser_v6_record_position import GEOMETRY_SOURCES, ROOM, PANEL, image_geometry_fixture
from replay_station_v6_record_position import observe_image_geometry


def fixture():
    # Keep the story-generated test untouched. For this supplemental test,
    # export a native project with only the Relay sprite widened to 24.
    _, raw = image_geometry_fixture()
    for _, token, target in GEOMETRY_SOURCES:
        raw = append_selected_sequence_step(raw, f"{ROOM}|{PANEL}|Open", ROOM_POSITION_VALUE_KIND,
                                            token, None, target, None)
    doc = parse_document(raw)
    rooms = []
    for room in doc.rooms:
        if room.name == ROOM:
            relay, = [h for h in room.hotspots if h.id == "Relay"]
            assert (relay.width, relay.height) == (16, 16) and relay.open_sprite_pixels is None
            widened = b"".join(row + row[-1:] * 8 for row in
                               (relay.sprite_pixels[i:i + 16] for i in range(0, 256, 16)))
            room = replace(room, hotspots=tuple(replace(h, width=24, sprite_pixels=widened)
                                                if h.id == "Relay" else h for h in room.hotspots))
        rooms.append(room)
    sequences = tuple(
        replace(s, condition_state=24)
        if (s.room, s.hotspot_id, s.verb, s.condition_variable, s.condition_state,
            s.condition_second_target, s.condition_second_value) ==
           (ROOM, PANEL, "Pull", "ImageWidth", 16, "var:ImageHeight", 16)
        else s for s in doc.interaction_sequences
    )
    assert sequences != doc.interaction_sequences
    return canonical_json(replace(doc, rooms=tuple(rooms), interaction_sequences=sequences))


def verify(output):
    output.mkdir(parents=True, exist_ok=True)
    raw = fixture()
    (output / "project-native.json").write_text(raw)
    archive = export_native_project(raw, Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]), output / "adventure.zip")
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    assert (game / "project.json").read_text() == raw
    report = run(game, output / "probe", game / "project.json", service_check_only=True,
                 service_observer=observe_image_geometry)
    assert report["service_check_passed"]
    # The replay's tint can only be set by the compound width=24,height=16 rule.
    observation = dict(report["service_observation"], image_size=[24, 16])
    (output / "non-square.json").write_text(json.dumps({
        "passed": True, "proof": observation, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")}
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
