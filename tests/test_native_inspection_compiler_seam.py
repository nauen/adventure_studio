from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_native_inspection import NativeInspectionPoint, bind_inspection_point
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_sequences import _identity
from station_actor_local_value_scenario import PANEL, READBACK, ROOM, seed


class NativeInspectionCompilerSeamTest(TestCase):
    def test_exact_selected_variant_adds_only_test_markers_in_copy(self):
        _, raw = seed()
        doc = parse_document(raw)
        selected = next(s for s in doc.interaction_sequences if
                        (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close"))
        point = NativeInspectionPoint(_identity(selected), READBACK[0][2], "stationtest1")
        bound = bind_inspection_point(doc, doc.interaction_sequences, point)
        self.assertIs(bound[0], selected)
        room = next(r for r in doc.rooms if r.name == ROOM)
        ordinary_source = scummc_room_source(room)
        args = (ordinary_source, ROOM, doc.interaction_sequences, doc.actors, doc.costumes, room)
        ordinary = inject_interaction_sequences(*args, inventory_rooms=doc.rooms)
        self.assertEqual(ordinary, inject_interaction_sequences(*args, inventory_rooms=doc.rooms, native_inspection=None))
        monitored = inject_interaction_sequences(*args, inventory_rooms=doc.rooms, native_inspection=bound)
        self.assertNotIn(point.marker, ordinary)
        for stage in ("before", "after"):
            self.assertEqual(monitored.count("AS-DIAG " + point.marker + " " + stage), 1)
        self.assertLess(monitored.index("AS-DIAG " + point.marker + " before"),
                        monitored.index("AS-DIAG " + point.marker + " after"))
        self.assertIn("sysPrint(", monitored)

    def test_stale_selection_and_unknown_variable_do_not_create_empty_proofs(self):
        _, raw = seed()
        doc = parse_document(raw)
        point = NativeInspectionPoint("Old|selection|Open", READBACK[0][2], "stationtest1")
        with self.assertRaisesRegex(ValueError, "nicht mehr eindeutig"):
            bind_inspection_point(doc, doc.interaction_sequences, point)
        unknown = NativeInspectionPoint("Old|selection|Open", "UnknownVariable", "stationtest1")
        with self.assertRaisesRegex(ValueError, "Spielwert"):
            bind_inspection_point(doc, doc.interaction_sequences, unknown)
