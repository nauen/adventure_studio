"""Room preview switching always labels the displayed room correctly."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_room_workspace import room_workspace_preview
from examples.build_lighthouse import EXAMPLE, author_project


class RoomWorkspacePreviewTest(unittest.TestCase):
    def test_editing_room_and_transition_destination_do_not_get_mixed(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(encoding="utf-8"), Path(work)))

        image, shown = room_workspace_preview(raw, "Workshop", "background")
        self.assertEqual(((320, 200), "Workshop"), (image.size, shown))
        self.assertEqual((120, 70, 180), image.getpixel((8, 8)))

        image, shown = room_workspace_preview(raw, "Workshop", "hotspots",
                                              hotspot="DoorLocalRestorePower", position=(48, 100))
        self.assertEqual(("Workshop", (255, 255, 255)), (shown, image.getpixel((48, 100))))
        image, shown = room_workspace_preview(raw, "Workshop", "walkboxes", walkbox=1)
        self.assertEqual(("Workshop", (255, 190, 60)), (shown, image.getpixel((24, 80))))

        image, shown = room_workspace_preview(raw, "Workshop", "arrival", hotspot="Back2")
        self.assertEqual(((640, 200), "Harbor"), (image.size, shown))
        self.assertEqual((255, 190, 60), image.getpixel((160, 100)))
        image, shown = room_workspace_preview(raw, "Workshop", "background")
        self.assertEqual(((320, 200), "Workshop"), (image.size, shown))
        self.assertEqual((None, None), room_workspace_preview(raw, "Workshop", "arrival", hotspot="Wire"))
