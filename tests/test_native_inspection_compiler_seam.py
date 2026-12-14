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

    def test_multiple_reads_are_scoped_to_one_point_and_one_prompt(self):
        from adventure_studio.scumm_inspection_watches import NativeInspectionWatches

        _, raw = seed()
        doc = parse_document(raw)
        sequence = next(s for s in doc.interaction_sequences if
                        (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Close"))
        room = next(r for r in doc.rooms if r.name == ROOM)
        watches = NativeInspectionWatches.from_selection(
            _identity(sequence), (READBACK[0][2], "object-state:Relay"), "stationtest1")
        bound = bind_inspection_point(doc, doc.interaction_sequences, watches)
        self.assertIs(bound[0], sequence)
        args = (scummc_room_source(room), ROOM, doc.interaction_sequences, doc.actors, doc.costumes, room)
        ordinary = inject_interaction_sequences(*args, inventory_rooms=doc.rooms)
        observed = inject_interaction_sequences(*args, inventory_rooms=doc.rooms, native_inspection=bound)
        self.assertNotIn("AS-DIAG", ordinary)
        self.assertNotIn("ASInspectionValue", ordinary)
        markers = [point.marker for point in watches.points]
        offsets = [observed.index(f"AS-DIAG {marker} {phase}")
                   for phase in ("before", "after") for marker in markers]
        self.assertEqual(offsets, sorted(offsets))
        self.assertEqual(observed.count("ASInspectionValue = getObjectState(Relay);"), 2)
        self.assertEqual(observed.count("sysPrint("), ordinary.count("sysPrint(") + 1)
