"""Author Station 7 through the regular combined Story/Studio project."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_actors import create_costume, move_actor, set_actor_costume, set_actor_initial_zclip, set_actor_talk_target
from adventure_studio.studio_sequences import (
    append_sequence_step, append_selected_sequence_step, author_exit_position,
    author_room_camera_plan, author_room_walkbox, author_room_walkbox_zplane,
    compose_story_project, import_room_background, import_room_sound, import_room_zplane,
    set_sequence_condition, author_use_rule, author_use_consumption, import_object_open_image,
)

EXAMPLE = Path(__file__).with_name("station_story.json")


def author_project(story: str, directory: Path) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    raw = compose_story_project(story)
    # Original 320x200 station rooms. The corridor's bulkhead is part of the
    # room painting, with an independent white-on-black native Z-plane PNG.
    for room, base in (("Control", (65, 88, 120)), ("Service", (80, 105, 125)),
                       ("Reactor", (55, 85, 75)), ("Airlock", (90, 90, 105))):
        image = Image.new("RGB", (320, 200), base)
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 144, 319, 199), fill=(52, 59, 66))
        draw.rectangle((0, 0, 319, 14), fill=(39, 49, 62))
        for x in range(0, 320, 32):
            draw.line((x, 150, x, 199), fill=(67, 73, 79))
        if room == "Control":
            draw.rectangle((80, 30, 240, 85), fill=(40, 55, 70))
            for x in (88, 136, 184):
                draw.rectangle((x, 38, x + 39, 72), fill=(108, 166, 185))
            draw.rectangle((76, 110, 244, 132), fill=(96, 102, 113))
        elif room == "Service":
            draw.rectangle((128, 24, 191, 142), fill=(74, 81, 91))
            for y in range(30, 138, 12):
                draw.rectangle((132, y, 187, y + 3), fill=(112, 121, 132))
            draw.rectangle((40, 40, 55, 55), fill=(220, 35, 65))
            draw.rectangle((80, 40, 95, 55), fill=(35, 185, 240))
        elif room == "Reactor":
            draw.rectangle((130, 32, 190, 132), fill=(81, 110, 113))
            draw.ellipse((141, 45, 179, 96), fill=(136, 196, 171))
            draw.rectangle((120, 132, 200, 143), fill=(95, 107, 108))
            # The opaque cooling-panel sprite covers this indicator until
            # correct coolant Use succeeds after the relay repair.
            draw.rectangle((240, 64, 255, 79), fill=(45, 205, 180))
        else:
            draw.rectangle((128, 28, 192, 143), fill=(71, 79, 91))
            draw.ellipse((142, 49, 178, 87), fill=(120, 156, 179))
            draw.rectangle((196, 68, 210, 94), fill=(122, 129, 145))
            # IM01 covers the red timeout indicator; IM02 is an orange
            # active window. The independent hatch indicator reveals green.
            draw.rectangle((40, 48, 55, 63), fill=(235, 30, 55))
            draw.rectangle((248, 48, 263, 63), fill=(25, 200, 125))
            draw.rectangle((68, 24, 83, 31), fill=(240, 160, 35))
        path = directory / (room.lower() + ".png")
        image.save(path)
        raw = import_room_background(raw, room, str(path))
        raw = author_room_camera_plan(raw, room, 60, 120, "follow_ego", True)

    # Keep the ordinary passages separate from both NPCs and alarm controls.
    for room, target, x, arrival in (
            ("Control", "Door", 280, (64, 120)),
            ("Service", "Back2", 16, (240, 120)),
            ("Service", "Door2", 296, (60, 120)),
            ("Reactor", "Back3", 120, (240, 120)),
            ("Reactor", "Door3", 280, (60, 120)),
            ("Airlock", "Back4", 120, (240, 120))):
        raw = author_exit_position(raw, room, target, x, 100, arrival_position=arrival)

    mask = Image.new("L", (320, 200), 0)
    ImageDraw.Draw(mask).rectangle((128, 24, 191, 142), fill=255)
    mask_path = directory / "service-z01.png"
    mask.save(mask_path)
    raw = import_room_zplane(raw, "Service", 1, str(mask_path))
    raw = author_room_walkbox(raw, "Service", 1, "8,75; 311,75; 311,144; 8,144")
    raw = author_room_walkbox_zplane(raw, "Service", 1, 1)
    for target, color, x, y, direction in (
            ("Technician", (230, 120, 45), 32, 85, "E"),
            ("Robot", (85, 195, 220), 288, 135, "W")):
        sprite = Image.new("RGBA", (24, 32), (0, 0, 0, 0))
        draw = ImageDraw.Draw(sprite)
        draw.rectangle((5, 2, 18, 9), fill=(193, 184, 159, 255))
        draw.rectangle((2, 10, 21, 25), fill=(*color, 255))
        draw.rectangle((4, 26, 9, 31), fill=(40, 45, 58, 255))
        draw.rectangle((14, 26, 19, 31), fill=(40, 45, 58, 255))
        if target == "Robot":
            draw.rectangle((7, 4, 16, 6), fill=(60, 70, 95, 255))
        else:
            draw.rectangle((5, 2, 18, 4), fill=(68, 55, 47, 255))
        path = directory / (target.lower() + ".png")
        sprite.save(path)
        costume = "Station" + target + "Costume"
        # Include the native walk and init animation slots, also usable on NPCs.
        raw = create_costume(raw, str(path), costume, playable=True)
        actor = "Speaker" + target
        raw = set_actor_costume(raw, actor, costume)
        raw = move_actor(raw, actor, "Service", x, y, direction)
        raw = set_actor_initial_zclip(raw, actor, 1)
        raw = set_actor_talk_target(raw, actor, "Service", target)

    siren = directory / "station-siren.voc"
    siren.write_bytes(original_voc_effect(frequency=660, duration_ms=5000))
    raw = import_room_sound(raw, "Service", "StationSiren", str(siren))
    raw = append_sequence_step(raw, "Service", "AlarmPanel", "Push",
                               "Spielvariable setzen", None, None, "var:Alarm", 1)
    raw = set_sequence_condition(raw, "Service|AlarmPanel|Push", "var:Alarm", 0)
    alarm = "Service|AlarmPanel|Push|var:Alarm|0"
    raw = append_selected_sequence_step(raw, alarm, "Objektzustand setzen", None, None, "AlarmPanel", 0)
    raw = append_selected_sequence_step(raw, alarm, "Sound starten", None, None, "StationSiren", None)
    # Native walkActorTo schedules a walk rather than waiting for its end.
    # Return from the verb script immediately so the other panel is operable.
    for actor, x, y in (("SpeakerTechnician", 264, 85), ("SpeakerRobot", 56, 135)):
        raw = append_selected_sequence_step(raw, alarm, "Actor laufen lassen", actor, None,
                                            None, None, x=x, y=y)
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Push",
                               "Spielvariable setzen", None, None, "var:AlarmAcknowledged", 1)
    raw = set_sequence_condition(raw, "Service|StatusPanel|Push", "var:Alarm", 1)
    raw = append_selected_sequence_step(raw, "Service|StatusPanel|Push|var:Alarm|1",
                                        "Objektzustand setzen", None, None, "StatusPanel", 0)
    # Story generates the local relay socket with a two-item ownership gate.
    # Only the clicked relay is consumed; the tool remains available.
    raw = author_use_consumption(raw, "Reactor", "DoorLocalRepairPower", True)
    raw = append_sequence_step(raw, "Reactor", "DoorLocalRepairPower", "Use",
                               "Spielvariable setzen", None, None, "var:MainPower", 1)
    raw = author_use_rule(raw, "Reactor", "CoolingPanel", "Coolant", "Kuehlkreislauf aktiviert.")
    raw = author_use_consumption(raw, "Reactor", "CoolingPanel", True)
    raw = append_sequence_step(raw, "Reactor", "CoolingPanel", "Use",
                               "Spielvariable setzen", None, None, "var:Cooling", 1)
    raw = set_sequence_condition(raw, "Reactor|CoolingPanel|Use", "var:MainPower", 1)
    raw = append_selected_sequence_step(raw, "Reactor|CoolingPanel|Use|var:MainPower|1",
                                        "Objektzustand setzen", None, None, "CoolingPanel", 0)
    # Enter the airlock only after both repairs. A harmless idempotent
    # state write extends the existing free-exit action rather than replacing it.
    raw = append_sequence_step(raw, "Reactor", "Door3", "WalkTo",
                               "Spielvariable setzen", None, None, "var:AirlockAccessed", 1,
                               condition_target="var:MainPower", condition_state=1)
    raw = set_sequence_condition(raw, "Reactor|Door3|WalkTo|var:MainPower|1",
                                 "var:MainPower", 1, second_target="var:Cooling",
                                 second_value=1, join="and")
    active = directory / "window-active.png"
    Image.new("RGB", (16, 16), (240, 160, 35)).save(active)
    raw = import_object_open_image(raw, "Airlock", "WindowPanel", str(active))
    raw = append_sequence_step(raw, "Airlock", "WindowPanel", "Push",
                               "Objekt-Zeitfenster starten", None, None, "WindowPanel", 12, x=2, y=0)
    raw = set_sequence_condition(raw, "Airlock|WindowPanel|Push", "var:AirlockOpened", 0)
    raw = append_sequence_step(raw, "Airlock", "HatchPanel", "Push",
                               "Spielvariable setzen", None, None, "var:AirlockOpened", 1)
    raw = set_sequence_condition(raw, "Airlock|HatchPanel|Push", "WindowPanel", 2)
    raw = append_selected_sequence_step(raw, "Airlock|HatchPanel|Push|WindowPanel|2",
                                        "Objektzustand setzen", None, None, "WindowPanel", 1)
    raw = append_selected_sequence_step(raw, "Airlock|HatchPanel|Push|WindowPanel|2",
                                        "Objektzustand setzen", None, None, "HatchPanel", 0)
    return canonical_studio_project(story, raw)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: PYTHONPATH=src python examples/build_station.py OUTPUT_DIRECTORY")
    directory = Path(sys.argv[1])
    saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
    (directory / "station.studio.json").write_text(saved, encoding="utf-8")
    story, native = parse_studio_project(saved)
    native = compose_story_project(story, native)
    (directory / "story.json").write_text(story, encoding="utf-8")
    (directory / "project.json").write_text(native, encoding="utf-8")
    export_document(parse_document(native), directory / "resources")


if __name__ == "__main__":
    main()
