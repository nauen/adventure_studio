"""Two foreground actors can change their draw order without walking."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from station_actor_draw_order_fixture import ACTOR, KIND, PANEL, ROOM, TARGETS, expected_native, input_project


class NativeActorLayerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.story, cls.original = parse_studio_project(input_project())

    def test_foreground_and_normal_order_survive_regular_save_and_native_export(self):
        raw = expected_native(self.original)
        story, native = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        for verb, layer in TARGETS.items():
            self.assertEqual(sequence_step_fields(native, f"{ROOM}|{PANEL}|{verb}", 0)[:5],
                             (KIND, ACTOR, None, None, layer))
        doc = parse_document(native)
        service = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(service), service.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, service,
                                             (*doc.sound_assets, *doc.device_sound_assets), inventory_rooms=doc.rooms)
        panel = source.split("object StatusPanel {", 1)[1]
        for verb, layer in TARGETS.items():
            case = panel.split(f"case {verb}:", 1)[1].split("case ", 1)[0]
            self.assertIn(f"getActorRoom({ACTOR}) == VAR_ROOM", case)
            self.assertRegex(case, rf"setCurrentActor\({ACTOR}\);\s+setActorLayer\({layer}\);")
            self.assertNotIn("walkActorTo(", case)
            self.assertNotIn("putActorAt(", case)
            self.assertNotIn("setActorZClip(", case)


    def test_signed_layer_values_and_escape_final_order_are_not_example_limited(self):
        scope = ROOM, PANEL, "Close"
        raw = append_sequence_step(self.original, *scope, KIND, ACTOR, None, None, -32768)
        raw = append_sequence_step(raw, *scope, KIND, ACTOR, None, None, 32767)
        raw = set_sequence_skippable(raw, "|".join(scope), True)
        doc = parse_document(raw)
        service = next(room for room in doc.rooms if room.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(service), ROOM, doc.interaction_sequences,
                                             doc.actors, doc.costumes, service,
                                             (*doc.sound_assets, *doc.device_sound_assets), inventory_rooms=doc.rooms)
        panel = source.split(f"object {PANEL} {{", 1)[1]
        close = panel.split("case Close:", 1)[1].split("case ", 1)[0]
        normal, skipped = close.split("} override {", 1)
        self.assertIn("setActorLayer(-32768);", normal)
        self.assertIn("setActorLayer(32767);", normal)
        self.assertNotIn("setActorLayer(-32768);", skipped)
        self.assertIn("setActorLayer(32767);", skipped)
        self.assertNotIn("setActorZClip", skipped)
        for invalid in (-32769, 32768, 0.5, True):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "Zeichenreihenfolge"):
                append_sequence_step(self.original, *scope, KIND, ACTOR, None, None, invalid)
