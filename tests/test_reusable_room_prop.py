"""Re-use authored room art and its click target without moving the source."""
import json
from importlib.util import find_spec
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import MoveObjectStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_service import change_position
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, import_object_base_image,
    object_movement_choices, object_movement_click_position,
    render_object_movement_preview, sequence_step_fields,
)
from examples.build_station import EXAMPLE, author_project

ROOM, NAME, TARGET = "Service", "TestLamp", "Control::TestLamp"
KIND = "Objekt versetzen"


def station():
    story = json.loads(EXAMPLE.read_text())
    story["story"]["items"].append({"id": NAME, "name": "Prueflampe",
                                    "description": "Die Lampe ist einsatzbereit.",
                                    "scene_id": "Control", "role": "decoration"})
    placed_story = change_position(json.dumps(story), NAME, 208, 72).story_json
    with TemporaryDirectory() as work:
        studio_story, raw = parse_studio_project(author_project(placed_story, Path(work)))
        art = Path(work) / "prueflampe.png"
        Image.new("RGB", (16,16), (225,80,180)).save(art)
        return studio_story, import_object_base_image(raw, "Control", NAME, str(art))



class ReusableRoomPropTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story, cls.raw = station()
        control = next(x for x in parse_document(compose_story_project(cls.story, cls.raw)).rooms if x.name == "Control")
        lamp = next(p for p in control.hotspots if p.id == NAME)
        assert (lamp.x, lamp.y) == (208, 72), "fixture lost authored position on story sync"

    def test_preview_uses_destination_geometry_and_saved_v6_dispatch(self):
        target = object_movement_click_position(self.raw, ROOM, TARGET, (119,87))
        self.assertEqual(target, (112,80))
        changed = append_sequence_step(self.raw, ROOM, "StatusPanel", "Open", KIND,
                                       None, None, TARGET, None, *target)
        story, reopened = parse_studio_project(canonical_studio_project(self.story, changed))
        self.assertEqual(sequence_step_fields(reopened, "Service|StatusPanel|Open", 0)[3:7],
                         (TARGET, 1, *target))
        doc = parse_document(compose_story_project(story, reopened))
        room = next(x for x in doc.rooms if x.name == ROOM)
        src = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                           doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn(f"object {TARGET};", src)
        self.assertIn(f"loadFlObject({TARGET},Control);", src)
        self.assertIn(f"drawObjectAt({TARGET},14,10);", src)
        self.assertNotIn(f"    object {NAME} {{", src)
        self.assertEqual(render_object_movement_preview(reopened, ROOM, TARGET, target).getpixel((116,84)),
                         room.palette[7])

    def test_normal_choices_explain_origin_and_exclude_context_bound_targets(self):
        choices = dict(object_movement_choices(parse_document(self.raw), ROOM))
        self.assertEqual(choices["Control: Prueflampe"], TARGET)
        self.assertNotIn("Control::Tool", choices.values())
        self.assertNotIn("Control::Door", choices.values())

    @unittest.skipUnless(find_spec("gradio"), "Studio dependencies unavailable")
    def test_gradio_keeps_existing_local_label_and_offers_foreign_prop(self):
        from adventure_studio.studio_gradio import make_app
        app = make_app()
        handler = next(fn for fn in app.fns.values()
                       if getattr(fn.fn, "__name__", "") == "native_action_labels")
        target = next(i for i, control in enumerate(handler.outputs) if control.elem_id == "native-action-target")
        choices = dict(handler.fn(KIND, self.raw, ROOM, target=TARGET)[target]["choices"])
        self.assertEqual(choices["Objekt: StatusPanel"], "StatusPanel")
        self.assertEqual(choices["Control: Prueflampe"], TARGET)

    def test_linker_tables_grow_with_distinct_room_loads_and_not_action_count(self):
        from adventure_studio.scumm_toolchain import floating_prop_link_options

        moves = tuple(MoveObjectStep(f"Props::P{i}", 0, 0) for i in range(24))
        same = SimpleNamespace(room=ROOM, steps=moves+moves)
        other = SimpleNamespace(room="Second", steps=moves)
        rooms = (SimpleNamespace(name=ROOM, hotspots=tuple(range(180))),
                 SimpleNamespace(name="Second", hotspots=()))
        doc = SimpleNamespace(rooms=rooms, interaction_sequences=(same, other), cursor_appearance=True)
        self.assertEqual(floating_prop_link_options(doc), ["-max-local","206","-max-flobj","26"])

    def test_nonportable_or_absent_and_out_of_bounds_are_not_emitted(self):
        for target, x, y in (("Control::Tool",112,80),("Control::Door",112,80),
                             ("Control::Absent",112,80),(TARGET,312,80)):
            with self.subTest(target=target), self.assertRaises(ValueError):
                append_sequence_step(self.raw, ROOM, "StatusPanel", "Open", KIND,
                                     None, None, target, None, x, y)


if __name__ == "__main__":
    unittest.main()
