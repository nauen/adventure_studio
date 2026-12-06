"""RED: two foreground actors can change their draw order without walking."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import sequence_step_fields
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
