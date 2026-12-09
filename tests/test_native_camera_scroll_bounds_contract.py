"""The camera can hold a composition without changing walkable space."""
from importlib.util import find_spec
import re
from unittest import TestCase, skipUnless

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
        primary = re.split(r"\bcase \w+:", code.split("case Pull:", 1)[1], maxsplit=1)[0]
        normal, skipped = primary.split("} override {", 1)
        self.assertEqual(normal.count("setRoomScroll(224, 384);"), 1)
        self.assertEqual(skipped.count("setRoomScroll(224, 384);"), 1)
        self.assertIn(f"case Push:\n            setRoomScroll(160, {room.geometry.room_width - 160});", code)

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

    @skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_normal_editor_shows_two_x_edges_and_an_operand_free_release(self):
        from adventure_studio.studio_gradio import make_app

        app = make_app()
        ids = {c["props"].get("elem_id"): c["id"] for c in app.config["components"]}
        labels, = [dep for dep in app.config["dependencies"]
                   if getattr(app.fns[dep["id"]].fn, "__name__", "") == "native_action_labels"]
        show = app.fns[labels["id"]].fn

        def form(kind):
            return dict(zip(labels["outputs"], show(kind, self.raw, DOOR[0]), strict=True))
        bounds = form(BOUND)
        self.assertEqual(bounds[ids["native-action-x"]]["label"], "Linke Kameragrenze (X)")
        self.assertEqual(bounds[ids["native-action-y"]]["label"], "Rechte Kameragrenze (X)")
        for control in ("native-action-x", "native-action-y"):
            self.assertTrue(bounds[ids[control]]["visible"])
            self.assertFalse(form(RELEASE)[ids[control]]["visible"])
        self.assertFalse(bounds[ids["native-action-target"]]["visible"])
