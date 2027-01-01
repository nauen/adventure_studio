"""Existing doors should reach a chosen entry object through ordinary Walk To."""
from importlib.util import find_spec
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase, skipUnless

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import author_exit_position
from examples.build_lighthouse import EXAMPLE, author_project


class NormalDoorObjectArrival(TestCase):
    def test_locked_door_keeps_its_gate_and_uses_the_chosen_workshop_entry(self):
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        doc = parse_document(raw)
        harbor = next(r for r in doc.rooms if r.name == "Harbor")
        original = next(o for o in harbor.hotspots if o.id == "Door")
        self.assertEqual(original.exit_destination, "Workshop")
        self.assertEqual(original.arrival_position, (60, 100))
        self.assertIn("ASArrivalX = 61;", scummc_room_source(harbor))
        edited = author_exit_position(raw, "Harbor", "Door", original.x, original.y,
                                      arrival_object="Back2")
        self.assertEqual(canonical_json(parse_document(edited)), edited)
        updated = next(r for r in parse_document(edited).rooms if r.name == "Harbor")
        script = scummc_room_source(updated).split("object Door {", 1)[1]
        walk = script.split("case WalkTo:", 1)[1].split("case ", 1)[0]
        self.assertIn("if(getObjectState(objA) == 2)", walk)
        transition = "startRoomWithEgo(Workshop::Back2, Workshop, -1, -1);"
        self.assertEqual(walk.count(transition), 1)
        self.assertLess(walk.index("if(getObjectState(objA) == 2)"), walk.index(transition))
        self.assertLess(walk.index(transition), walk.index("} else {"))
        self.assertIn("The door is locked.", walk)
        self.assertNotIn("ASArrivalX", walk)

    def test_existing_coordinate_route_and_object_route_can_share_the_target(self):
        from adventure_studio.scumm_assets import write_game_sources
        from adventure_studio.studio_sequences import compose_story_project, exit_arrival_info, exit_arrival_objects
        with TemporaryDirectory() as work:
            folder = Path(work)
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), folder))
            # MachineRoom::Back3 already uses saved coordinates for Workshop.
            raw = author_exit_position(raw, "Harbor", "Door", 240, 100, arrival_object="Door2")
            story_synced = compose_story_project(story, raw)
            self.assertEqual(story_synced, raw)
            self.assertEqual(exit_arrival_info(raw, "Harbor", "Door")[:2], ("Workshop", (280, 100)))
            choices, chosen = exit_arrival_objects(raw, "Harbor", "Door")
            self.assertEqual(chosen, "Door2")
            self.assertIn("Back2", dict(choices).values())
            self.assertNotIn("Door", dict(choices).values())
            with self.assertRaisesRegex(ValueError, "Eintrittsobjekt .* fehlt im Zielraum"):
                author_exit_position(raw, "Harbor", "Door", 240, 100, arrival_object="Door")
            with self.assertRaisesRegex(ValueError, "ohne separate Ankunftskoordinaten"):
                author_exit_position(raw, "Harbor", "Door", 240, 100, arrival_object="Back2",
                                     arrival_position=(60, 100))
            write_game_sources(parse_document(raw).rooms, folder / "linked")
            harbor = (folder / "linked" / "Harbor.scc").read_text()
            self.assertIn("object Workshop::Door2;", harbor)
            workshop = (folder / "linked" / "Workshop.scc").read_text().split("local script entry()", 1)[1]
            self.assertIn("if (VAR_WALKTO_OBJ == 0) {\n            if (ASArrivalX != 0)", workshop)
            self.assertNotIn("VAR_WALKTO_OBJ = ", workshop)
            self.assertIn("setActorStanding();", workshop)
            legacy = (folder / "linked" / "MachineRoom.scc").read_text()
            self.assertIn("ASArrivalX = 241;", legacy)
            self.assertNotIn("if (VAR_WALKTO_OBJ == 0)", legacy)
            restored = author_exit_position(raw, "Harbor", "Door", 240, 100, arrival_position=(60, 100))
            self.assertEqual(exit_arrival_objects(restored, "Harbor", "Door")[1], None)
            self.assertEqual(exit_arrival_info(restored, "Harbor", "Door")[1], (60, 100))

    @skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_saving_the_door_refreshes_its_saved_preview_in_the_same_event(self):
        from adventure_studio.studio_gradio import make_app
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = make_app().fns.values()
        save = next(binding for binding in callbacks
                    if getattr(binding.fn, "__name__", "") == "native_exit_author")
        records = {component.elem_id for component in save.outputs if hasattr(component, "elem_id")}
        self.assertTrue({"native-arrival-preview", "native-arrival-target"} <= records)
        result = save.fn(raw, "Harbor", "Door", 240, 100, None, None, "Back2")
        updated, note, preview, summary = result
        self.assertEqual(note, "Raumausgang Door für Harbor gespeichert")
        self.assertEqual(summary, "Workshop: Ankunft an back (Back2)")
        self.assertEqual(preview.getpixel((120, 100)), (255, 190, 60))
        actual = next(o for r in parse_document(updated).rooms if r.name == "Harbor"
                      for o in r.hotspots if o.id == "Door")
        self.assertEqual((actual.arrival_object, actual.arrival_position), ("Back2", None))

    @skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_equivalent_room_refresh_does_not_replace_an_unsaved_arrival_choice(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app
        with TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = make_app().fns.values()
        refresh = next(binding.fn for binding in callbacks
                       if getattr(binding.fn, "__name__", "") == "native_position_form")
        *fields, context, caption = refresh(raw, "Harbor", "Door", None)
        self.assertIn(("back (Back2)", "Back2"), fields[-1]["choices"])
        self.assertEqual(refresh(raw, "Harbor", "Door", context),
                         tuple(gr.skip() for _ in range(len(fields) + 2)))
        moved = author_exit_position(raw, "Harbor", "Door", 240, 100, arrival_object="Back2")
        *saved, changed, caption = refresh(moved, "Harbor", "Door", context)
        self.assertEqual(caption, "Harbor / Door: 240,100")
        self.assertNotEqual(changed, context)
        self.assertEqual(saved[-1]["value"], "Back2")
