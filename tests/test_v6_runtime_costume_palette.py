"""Linked room palettes include newly selected costumes, not just starting outfits."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_project import _align_costume_room_palettes, parse_document
from calibrate_v6_costume_preload import COAT_COLOR, COSTUME, ROOM, control_project, costume_fixture


class V6RuntimeCostumePaletteTest(unittest.TestCase):
    def test_change_only_costume_has_its_authored_rgb_on_the_linked_room_indices(self):
        with TemporaryDirectory() as work:
            _, changed = control_project(Path(work))
        doc = parse_document(changed)
        assert not any(actor.costume == COSTUME for actor in doc.actors)
        rooms, costumes = _align_costume_room_palettes(doc)
        room = next(room for room in rooms if room.name == ROOM)
        coat = next(costume for costume in costumes if costume.name == COSTUME)
        # Body pixel taken from the actual distinctly colored costume fixture.
        frame = coat.frames[0]
        slot = frame.pixels[10 + 16 * frame.width]
        self.assertNotEqual(slot, 0)
        self.assertEqual(coat.palette[coat.palette_first + slot], COAT_COLOR)
        self.assertEqual(room.palette[coat.palette_first + slot], COAT_COLOR)

    def test_merely_imported_unused_costume_does_not_change_room_palette(self):
        with TemporaryDirectory() as work:
            _, without_change = costume_fixture(Path(work))
        rooms, _ = _align_costume_room_palettes(parse_document(without_change))
        room = next(room for room in rooms if room.name == ROOM)
        self.assertNotIn(COAT_COLOR, room.palette[16:48])
