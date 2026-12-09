"""A scene can repartition the screen without permanently changing the verb bar."""
import json
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import (append_sequence_step, sequence_playfield_context,
                                               set_sequence_playfield, set_sequence_skippable)

KEY = "Harbor|Door|Push"


class V6PlayfieldBoundsTest(TestCase):
    def source(self, top, bottom, *, skip=True):
        raw = canonical_json(GameDocument("Scene", (scrolling_fixture(), destination_fixture())))
        doc = json.loads(append_sequence_step(raw, "Harbor", "Door", "Push",
                                              "Warten", None, None, None, 1))
        doc["interaction_sequences"][0]["playfield_bounds"] = [top, bottom]
        editor = json.dumps(doc)
        if skip:
            editor = set_sequence_skippable(editor, KEY, True)
        model = parse_document(editor)
        self.assertEqual(model, parse_document(canonical_json(model)))
        room = model.rooms[0]
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            model.interaction_sequences, model.actors, model.costumes,
                                            room, inventory_rooms=model.rooms)

    def test_native_boundaries_and_standard_restoration(self):
        for skip in (False, True):
            with self.subTest(skip=skip):
                code = self.source(16, 136, skip=skip).split("case Push:", 1)[1].split("case LookAt:", 1)[0]
                self.assertIn("setScreen(16, 136);", code)
                self.assertEqual(code.count("setScreen(0, 144);"), 1)
                self.assertLess(code.index("softUserPutOff();"), code.index("setScreen(16, 136);"))
                self.assertLess(code.index("delaySeconds(1);"), code.index("setScreen(0, 144);"))
                self.assertLess(code.index("ResRoom::ASRedrawActiveVerbs();"), code.index("softUserPutOn();"))
                self.assertNotIn("showVerbs(", code)
                if skip:
                    self.assertIn("cutscene(-1)", code)
                    self.assertIn("try {", code)
                    # A wait has no lasting skip effects. ScummC forbids empty blocks.
                    self.assertNotIn("} override {", code)
                    self.assertLess(code.index("delaySeconds(1);"), code.index("setScreen(0, 144);"))

    def test_normal_editor_saves_clears_and_rejects_stale_scenes(self):
        raw = canonical_json(GameDocument("Scene", (scrolling_fixture(), destination_fixture())))
        authored = append_sequence_step(raw, "Harbor", "Door", "Push", "Warten", None, None, None, 1)
        initial = sequence_playfield_context(authored, KEY)
        saved = set_sequence_playfield(authored, KEY, 16, 136, initial)
        current = sequence_playfield_context(saved, KEY)
        self.assertEqual(current[-1], (16, 136))
        with self.assertRaisesRegex(ValueError, "gewählten Szene"):
            set_sequence_playfield(saved, KEY, 0, 144, initial)
        with self.assertRaisesRegex(ValueError, "ganzen Pixeln"):
            set_sequence_playfield(saved, KEY, None, 144, current)
        self.assertEqual(set_sequence_playfield(saved, KEY, None, None, current), authored)

    def test_geometry_does_not_make_an_empty_or_outside_main_screen(self):
        for top, bottom in ((-1, 150), (137, 137), (188, 144), (0, 201)):
            with self.subTest(top=top, bottom=bottom), self.assertRaisesRegex(ValueError, "Spielbereich"):
                self.source(top, bottom)
