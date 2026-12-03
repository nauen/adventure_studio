"""LH06: keep visual workshop edits in the combined project's export inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    author_exit_position, author_hotspot_position, author_room_walkbox,
    compose_story_project, import_room_background,
)
from examples.build_lighthouse import EXAMPLE, author_project


class LighthouseRoomWorkspaceTest(unittest.TestCase):
    def test_existing_workshop_edits_survive_combined_save_and_export(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(encoding="utf-8"), folder))
            original = {room.name: room for room in parse_document(raw).rooms}
            with Image.open(folder / "workshop.png") as original_background:
                background = original_background.copy()
            marker = (39, 197, 173)
            ImageDraw.Draw(background).rectangle((48, 77, 64, 96), fill=marker)
            graphic = folder / "workshop-edited.png"
            background.save(graphic)
            raw = import_room_background(raw, "Workshop", str(graphic))
            raw = author_hotspot_position(raw, "Workshop", "DoorLocalRestorePower", 48, 100)
            corners = ((40, 80), (296, 80), (296, 145), (40, 145))
            raw = author_room_walkbox(raw, "Workshop", 1, "; ".join(f"{x},{y}" for x, y in corners))
            raw = author_exit_position(raw, "Harbor", "Door", 240, 100, arrival_position=(108, 120))

            saved = folder / "lighthouse-edited.studio.json"
            saved.write_text(canonical_studio_project(story, raw), encoding="utf-8")
            reopened_story, reopened_raw = parse_studio_project(saved.read_text(encoding="utf-8"))
            self.assertEqual(story, reopened_story)
            for stage, source in (
                ("edited", raw),
                ("reopened", reopened_raw),
                ("export input", compose_story_project(reopened_story, reopened_raw)),
            ):
                with self.subTest(stage=stage):
                    rooms = {room.name: room for room in parse_document(source).rooms}
                    workshop = rooms["Workshop"]
                    self.assertEqual(corners, workshop.walkboxes[0].corners)
                    self.assertEqual(marker, workshop.palette[workshop.pixels[85 * 320 + 57]])
                    hotspots = {hotspot.id: hotspot for hotspot in workshop.hotspots}
                    self.assertEqual((48, 100), (hotspots["DoorLocalRestorePower"].x,
                                                 hotspots["DoorLocalRestorePower"].y))
                    self.assertEqual("Harbor", hotspots["Back2"].exit_destination)
                    self.assertEqual(original["Workshop"].use_rules, workshop.use_rules)
                    door = next(h for h in rooms["Harbor"].hotspots if h.id == "Door")
                    self.assertEqual(("Workshop", (108, 120)), (door.exit_destination, door.arrival_position))
                    self.assertEqual(original["MachineRoom"], rooms["MachineRoom"])
