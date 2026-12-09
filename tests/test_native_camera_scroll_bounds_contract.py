"""The camera can hold a composition without changing walkable space."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from test_scumm_camera_cues import destination_fixture, scrolling_fixture

BOUND = "Kamerabereich begrenzen"
RELEASE = "Kamerabereich freigeben"
DOOR = ("Harbor", "Door", "Pull")
KEY = "|".join(DOOR)


class CameraScrollBoundsContract(TestCase):
    def setUp(self):
        room = scrolling_fixture()
        self.assertEqual(room.name, DOOR[0])
        self.assertTrue(any(h.id == DOOR[1] for h in room.hotspots))
        self.raw = canonical_json(GameDocument("CameraRange", (room, destination_fixture())))

    def test_limit_two_edges_and_restore_the_rooms_actual_width(self):
        raw = append_sequence_step(self.raw, *DOOR, BOUND, None, None, None, None, x=224, y=384)
        raw = append_sequence_step(raw, DOOR[0], DOOR[1], "Push", RELEASE, None, None, None, None)
        raw = set_sequence_skippable(raw, KEY, True)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(doc.rooms[0].walkboxes, parse_document(self.raw).rooms[0].walkboxes)
        self.assertEqual(sequence_step_fields(raw, KEY, 0)[:7], (BOUND, None, None, None, None, 224, 384))
        room = doc.rooms[0]
        code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors,
                                            doc.costumes, room, inventory_rooms=doc.rooms)
        start, end = code.index("case Pull:"), code.index("case Push:")
        self.assertEqual(code[start:end].count("setRoomScroll(224, 384);"), 2)
        self.assertIn(f"setRoomScroll(160, {room.geometry.room_width - 160});", code[end:])

    def test_reversed_edges_do_not_silently_change_the_authored_view(self):
        with self.assertRaisesRegex(ValueError, "Kamerabereich"):
            append_sequence_step(self.raw, *DOOR, BOUND, None, None, None, None, x=384, y=224)

    def test_equal_edges_hold_one_composition_without_freezing_the_actor(self):
        raw = append_sequence_step(self.raw, *DOOR, BOUND, None, None, None, None, x=256, y=256)
        doc = parse_document(raw)
        room = doc.rooms[0]
        code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors,
                                            doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn("setRoomScroll(256, 256);", code)
        self.assertNotIn("actorFreeze(", code)
