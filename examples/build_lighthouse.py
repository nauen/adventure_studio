"""Author the playable Lighthouse project using the same operations as Studio.

Usage from the repository root:
    PYTHONPATH=src python examples/build_lighthouse.py OUTPUT_DIRECTORY
The resulting lighthouse.studio.json is the editable combined project.
"""
from pathlib import Path
import sys

from PIL import Image, ImageDraw

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.studio_actors import create_costume, move_actor, set_actor_costume, set_actor_talk_target
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    author_exit_connection, author_exit_position, author_room_camera_plan, author_room_walkbox,
    author_use_consumption, author_room_walkbox_zplane, import_room_zplane,
    author_room_scale_curve,
    append_sequence_step, append_selected_sequence_step, compose_story_project, import_room_background,
    set_sequence_condition,
)

EXAMPLE = Path(__file__).with_name("lighthouse_story.json")


def author_project(story: str, directory: Path, *, include_foreground_mask: bool = True, include_native_ending: bool = True) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    raw = compose_story_project(story)
    # Original small pixel-art backgrounds, with a clear foreground for
    # actors and objects. The upper right wall/sky stays clear of hotspots.
    harbor = Image.new("RGB", (640, 200), (70, 130, 190))
    draw = ImageDraw.Draw(harbor)
    draw.polygon([(0, 40), (22, 32), (82, 33), (110, 42), (157, 41),
                  (172, 57), (0, 57)], fill=(56, 83, 117))
    draw.rectangle((0, 79, 639, 149), fill=(37, 76, 110))
    for x in range(0, 640, 42):
        draw.line((x, 87, x + 23, 87), fill=(88, 123, 151), width=2)
        draw.line((x + 9, 118, x + 34, 118), fill=(54, 95, 131), width=2)
    draw.rectangle((35, 29, 59, 105), fill=(211, 210, 198))
    draw.rectangle((31, 24, 63, 38), fill=(52, 65, 87))
    draw.polygon([(27, 24), (47, 10), (67, 24)], fill=(107, 62, 57))
    draw.rectangle((39, 27, 55, 34), fill=(104, 115, 129))
    draw.rectangle((216, 75, 277, 125), fill=(151, 110, 92))
    draw.polygon([(208, 75), (246, 60), (285, 75)], fill=(68, 51, 61))
    draw.rectangle((236, 91, 259, 125), fill=(49, 40, 43))
    draw.rectangle((0, 145, 639, 199), fill=(97, 77, 66))
    for y in range(150, 200, 12):
        draw.line((0, y, 639, y), fill=(65, 52, 49))
    harbor_path = directory / "harbor.png"
    harbor.save(harbor_path)

    workshop = Image.new("RGB", (320, 200), (120, 70, 180))
    draw = ImageDraw.Draw(workshop)
    draw.rectangle((0, 136, 319, 199), fill=(68, 61, 70))
    for x in range(0, 320, 32):
        draw.line((x, 136, x, 199), fill=(46, 44, 54))
    draw.rectangle((100, 54, 149, 135), fill=(91, 65, 63))
    draw.rectangle((109, 65, 143, 135), fill=(48, 41, 52))
    draw.rectangle((12, 72, 81, 127), fill=(84, 64, 59))
    for y in (78, 100, 122):
        draw.rectangle((10, y, 83, y + 3), fill=(166, 133, 111))
    draw.rectangle((21, 86, 31, 99), fill=(123, 131, 144))
    draw.rectangle((43, 107, 57, 121), fill=(149, 89, 84))
    draw.rectangle((192, 104, 300, 112), fill=(150, 110, 90))
    draw.rectangle((197, 112, 203, 140), fill=(76, 57, 55))
    draw.rectangle((289, 112, 295, 140), fill=(76, 57, 55))
    draw.rectangle((222, 90, 248, 103), fill=(90, 99, 114))
    workshop_path = directory / "workshop.png"
    workshop.save(workshop_path)

    raw = import_room_background(raw, "Harbor", str(harbor_path))
    raw = import_room_background(raw, "Workshop", str(workshop_path))
    raw = author_room_camera_plan(raw, "Harbor", 60, 100, "follow_ego", True)
    raw = author_room_camera_plan(raw, "Workshop", 60, 100, "follow_ego", True)
    raw = author_exit_position(raw, "Harbor", "Door", 240, 100, arrival_position=(60, 100))
    workshop_room = next(r for r in parse_document(raw).rooms if r.name == "Workshop")
    if any(h.id == "Back2" for h in workshop_room.hotspots):
        raw = author_exit_position(raw, "Workshop", "Back2", 120, 100,
                                   arrival_position=(160, 100))
        # Two further compact rooms, using the existing PNG and exit authoring operations.
        machine = Image.new("RGB", (320, 200), (80, 95, 115))
        draw = ImageDraw.Draw(machine)
        draw.rectangle((0, 136, 319, 199), fill=(52, 57, 64))
        draw.rectangle((40, 54, 100, 127), fill=(95, 78, 64))
        draw.ellipse((48, 65, 92, 109), fill=(175, 151, 110), outline=(62, 53, 47), width=4)
        draw.line((70, 87, 136, 87, 136, 120), fill=(175, 151, 110), width=5)
        draw.rectangle((265, 55, 307, 135), fill=(58, 64, 71))
        # Foreground machinery is painted and masked with matching bounds.
        draw.rectangle((152, 24, 215, 142), fill=(103, 91, 73))
        draw.rectangle((160, 32, 207, 134), fill=(77, 67, 58))
        for y in range(40, 130, 12):
            draw.line((165, y, 202, y), fill=(140, 123, 94), width=3)
        mask = Image.new("L", machine.size, 0)
        ImageDraw.Draw(mask).rectangle((152, 24, 215, 142), fill=255)
        mask_path = directory / "machine-z01.png"
        mask.save(mask_path)
        lantern = Image.new("RGB", (320, 200), (40, 45, 75))
        draw = ImageDraw.Draw(lantern)
        draw.rectangle((0, 136, 319, 199), fill=(67, 63, 70))
        draw.rectangle((134, 45, 186, 128), fill=(86, 88, 98))
        draw.ellipse((143, 50, 177, 86), fill=(111, 108, 108))
        draw.rectangle((145, 88, 175, 121), fill=(70, 68, 80))
        # The opaque authored LampCover conceals this light until native
        # state 0 hides it. Keep the lamp's indicator and switch separated.
        draw.rectangle((160, 64, 175, 79), fill=(255, 220, 75))
        for name, image, filename in (("MachineRoom", machine, "machine.png"),
                                      ("LanternRoom", lantern, "lantern.png")):
            path = directory / filename
            image.save(path)
            raw = import_room_background(raw, name, str(path))
            raw = author_room_camera_plan(raw, name, 60, 100, "follow_ego", True)
        if include_foreground_mask:
            raw = import_room_zplane(raw, "MachineRoom", 1, str(mask_path))
        for room, target, x, arrival in (
                ("Workshop", "Door2", 280, (60, 100)),
                ("MachineRoom", "Back3", 120, (240, 100)),
                ("MachineRoom", "Door3", 280, (60, 100)),
                ("LanternRoom", "Back4", 120, (240, 100))):
            raw = author_exit_position(raw, room, target, x, 100, arrival_position=arrival)
    else:
        raw = author_exit_connection(raw, "Workshop", "WorkshopExit", "Harbor")
        raw = author_exit_position(raw, "Workshop", "WorkshopExit", 120, 100,
                                   arrival_position=(160, 100))
    # Own transparent PNG costume, imported through the same authoring
    # functions as the Studio. The Story's facing line supplies its native speaker.
    npc = Image.new("RGBA", (32, 48), (0, 0, 0, 0))
    draw = ImageDraw.Draw(npc)
    draw.rectangle((8, 3, 24, 7), fill=(42, 48, 65, 255))
    draw.rectangle((5, 7, 26, 10), fill=(42, 48, 65, 255))
    draw.rectangle((10, 11, 23, 18), fill=(215, 164, 120, 255))
    draw.rectangle((9, 12, 12, 13), fill=(49, 40, 43, 255))
    draw.rectangle((4, 19, 27, 38), fill=(195, 40, 45, 255))
    draw.rectangle((2, 22, 5, 34), fill=(195, 40, 45, 255))
    draw.rectangle((26, 22, 29, 34), fill=(195, 40, 45, 255))
    draw.rectangle((13, 19, 17, 26), fill=(244, 224, 172, 255))
    draw.line((16, 27, 16, 37), fill=(112, 31, 39, 255))
    draw.rectangle((8, 39, 14, 45), fill=(50, 50, 68, 255))
    draw.rectangle((18, 39, 24, 45), fill=(50, 50, 68, 255))
    draw.rectangle((5, 46, 14, 47), fill=(34, 30, 34, 255))
    draw.rectangle((18, 46, 27, 47), fill=(34, 30, 34, 255))
    npc_path = directory / "harbor_master.png"
    npc.save(npc_path)
    raw = create_costume(raw, str(npc_path), "HarborMasterCoat")
    raw = set_actor_costume(raw, "SpeakerHarborMaster", "HarborMasterCoat")
    raw = move_actor(raw, "SpeakerHarborMaster", "Harbor", 160, 130, "W")
    raw = set_actor_talk_target(raw, "SpeakerHarborMaster", "Harbor", "HarborMaster")
    if any(rule.target_id == "DoorLocalRestorePower" for room in parse_document(raw).rooms
           for rule in room.use_rules):
        raw = author_use_consumption(raw, "Workshop", "DoorLocalRestorePower", True)
    lantern_room = next((r for r in parse_document(raw).rooms if r.name == "LanternRoom"), None)
    if include_native_ending and lantern_room and {"LampCover", "LightSwitch"} <= {h.id for h in lantern_room.hotspots}:
        raw = append_sequence_step(raw, "LanternRoom", "LightSwitch", "Push",
                                   "Objektzustand setzen", None, None, "LampCover", 0)
        raw = set_sequence_condition(raw, "LanternRoom|LightSwitch|Push",
                                     "Workshop::DoorLocalRestorePower", 2)
        raw = append_sequence_step(raw, "Harbor", "HarborMaster", "TalkTo",
                                   "Gesprochene Zeile", "SpeakerHarborMaster", None, None, None,
                                   subtitle="Das Leuchtfeuer brennt wieder!",
                                   condition_target="LanternRoom::LampCover", condition_state=0)
        raw = append_selected_sequence_step(
            raw, "Harbor|HarborMaster|TalkTo|LanternRoom::LampCover|0",
            "Spiel beenden", None, None, None, None)
    # Keep authored access points reachable while restricting walks to
    # the interactive strip below the room's upper scenery.
    for room in parse_document(raw).rooms:
        right = room.geometry.room_width - 24
        raw = author_room_walkbox(raw, room.name, 1,
                                  f"24,80; {right},80; {right},145; 24,145")
        if room.name == "MachineRoom" and room.zplanes:
            raw = author_room_walkbox_zplane(raw, room.name, 1, 1)
        if room.name == "LanternRoom":
            raw = author_room_scale_curve(raw, room.name, 1, 80, 70, 255, 155, "1")
    return canonical_studio_project(story, raw)


def main() -> None:
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--browser-mask"):
        raise SystemExit("Usage: PYTHONPATH=src python examples/build_lighthouse.py OUTPUT_DIRECTORY [--browser-mask]")
    directory = Path(sys.argv[1])
    saved = author_project(EXAMPLE.read_text(encoding="utf-8"), directory,
                           include_foreground_mask=len(sys.argv) == 2)
    project_path = directory / "lighthouse.studio.json"
    project_path.write_text(saved, encoding="utf-8")
    story, native = parse_studio_project(project_path.read_text(encoding="utf-8"))
    native = compose_story_project(story, native)
    (directory / "story.json").write_text(story, encoding="utf-8")
    (directory / "project.json").write_text(native, encoding="utf-8")
    export_document(parse_document(native), directory / "resources")
    print(project_path)


if __name__ == "__main__":
    main()
