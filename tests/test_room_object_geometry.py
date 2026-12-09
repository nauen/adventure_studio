"""Contract: object artwork and the legacy interaction point are independent."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import ROOM_POSITION_VALUE_KIND, canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_state_list, sequence_step_fields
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
            self.assertIn(f"if (getObjectOwner(Door2) == 15) {{ if (getObjectX(Door2) >= 0) {{ "
                          f"ASGameVar_{target} = getRoomObject{axis.title()}(Door2); }} }}",
                          source)

    def test_rejects_an_object_not_declared_in_this_room(self):
        with self.assertRaisesRegex(ValueError, "Objekt aus diesem Raum"):
            self.measure(self.raw, "object-image", "width", "ImageWidth", "NotInService")

    @unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_editor_lists_and_reopens_the_artwork_measure(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        ids = {x["props"].get("elem_id"): x["id"] for x in app.config["components"]}
        binding, = [d for d in app.config["dependencies"]
                    if getattr(app.fns[d["id"]].fn, "__name__", "") == "native_step_update"]
        raw = self.measure(self.raw, "object-image", "width", "ImageWidth")
        reopened = app.fns[binding["id"]].fn(raw, "|".join(KEY), 0)
        source = dict(zip(binding["outputs"], reopened, strict=True))[ids["native-action-actor"]]
        self.assertEqual(source["value"], "object-image:width:Door2")
        for caption, token in (
            ("Bildkante links", "object-image:x:Door2"), ("Bildkante oben", "object-image:y:Door2"),
            ("Bildbreite", "object-image:width:Door2"), ("Bildhöhe", "object-image:height:Door2"),
            ("X (Objekt-Anlaufpunkt)", "object:x:Door2"),
        ):
            self.assertIn((f"Zum Reaktorraum · {caption}", token), source["choices"])

    def test_dynamic_destination_is_guarded_before_the_native_image_query(self):
        raw, list_id = save_state_list(self.raw, None, "Messwerte", (0, 0))
        raw = self.measure(raw, "object-image", "width", f"cellvar:{list_id}:Index")
        doc = parse_document(raw)
        room = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, state_lists=doc.state_lists)
        line, = [s for s in source.splitlines() if "getRoomObjectWidth(Door2)" in s]
        self.assertIn("getObjectOwner(Door2) == 15 && ASGameVar_Index >= 1 && ASGameVar_Index <= 2", line)
        self.assertIn("if (getObjectX(Door2) >= 0)", line)
