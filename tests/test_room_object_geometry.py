"""Contract: object artwork and the legacy interaction point are independent."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import ROOM_POSITION_VALUE_KIND, canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from examples.build_station import EXAMPLE, author_project

KEY = ("Service", "StatusPanel", "Close")


class RoomObjectGeometryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def measure(self, raw, subject_kind, axis, name, obj="Door2"):
        return append_sequence_step(raw, *KEY, ROOM_POSITION_VALUE_KIND,
                                    f"{subject_kind}:{axis}:{obj}", None, f"var:{name}", None)

    def test_artwork_geometry_and_walk_point_are_distinct_roundtrip_operands(self):
        raw = self.measure(self.raw, "object", "x", "WalkX")
        for axis in ("x", "y", "width", "height"):
            raw = self.measure(raw, "object-image", axis, "Image" + axis.title())
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        room = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms)
        self.assertIn("ASGameVar_WalkX = getObjectX(Door2);", source)
        for i, axis in enumerate(("x", "y", "width", "height"), 1):
            target = "Image" + axis.title()
            self.assertEqual(sequence_step_fields(raw, "|".join(KEY), i)[:4],
                             (ROOM_POSITION_VALUE_KIND, f"object-image:{axis}:Door2", None, f"var:{target}"))
            self.assertIn(f"if (getObjectOwner(Door2) == 15) {{ ASGameVar_{target} = getRoomObject{axis.title()}(Door2); }}",
                          source)

    def test_rejects_an_object_not_declared_in_this_room(self):
        with self.assertRaisesRegex(ValueError, "Objekt aus diesem Raum"):
            self.measure(self.raw, "object-image", "width", "ImageWidth", "NotInService")
