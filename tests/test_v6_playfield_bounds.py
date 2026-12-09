"""The second v6 operand is a bottom edge, never a height."""
import json
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step


class V6PlayfieldBoundsTest(TestCase):
    def source(self, top, bottom):
        raw = canonical_json(GameDocument("Scene", (scrolling_fixture(), destination_fixture())))
        doc = json.loads(append_sequence_step(raw, "Harbor", "Door", "Push",
                                              "Warten", None, None, None, 1))
        doc["interaction_sequences"][0]["steps"] = [
            {"type": "playfield_bounds", "top": top, "bottom": bottom}
        ]
        model = parse_document(json.dumps(doc))
        self.assertEqual(model, parse_document(canonical_json(model)))
        room = model.rooms[0]
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            model.interaction_sequences, model.actors, model.costumes,
                                            room, inventory_rooms=model.rooms)

    def test_native_boundaries_and_standard_restoration(self):
        for top, bottom in ((16, 136), (0, 144), (0, 200)):
            with self.subTest(top=top, bottom=bottom):
                self.assertIn(f"setScreen({top}, {bottom});", self.source(top, bottom))

    def test_geometry_does_not_make_an_empty_or_outside_main_screen(self):
        for top, bottom in ((-1, 150), (137, 137), (188, 144), (0, 201)):
            with self.subTest(top=top, bottom=bottom), self.assertRaisesRegex(ValueError, "Spielbereich"):
                self.source(top, bottom)
