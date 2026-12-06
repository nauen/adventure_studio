"""RED: two foreground actors can change their draw order without walking."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from examples.build_station import EXAMPLE, author_project

KIND = "Zeichenreihenfolge der Figur ändern"
ACTOR = "SpeakerRobot"
TARGETS = {"Service|StatusPanel|Close": -1, "Service|StatusPanel|Pull": 0}


class NativeActorLayerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_foreground_and_normal_order_survive_regular_save_and_native_export(self):
        raw = self.original
        for identity, layer in TARGETS.items():
            raw = append_sequence_step(raw, *identity.split("|"), KIND, ACTOR, None, None, layer)
        story, native = parse_studio_project(canonical_studio_project(self.story, raw))
        self.assertEqual(story, self.story)
        for identity, layer in TARGETS.items():
            self.assertEqual(sequence_step_fields(native, identity, 0)[:5],
                             (KIND, ACTOR, None, None, layer))
        doc = parse_document(native)
        service = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(service), service.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes, service,
                                             (*doc.sound_assets, *doc.device_sound_assets), inventory_rooms=doc.rooms)
        panel = source.split("object StatusPanel {", 1)[1]
        for verb, layer in (("Close", -1), ("Pull", 0)):
            case = panel.split(f"case {verb}:", 1)[1].split("case ", 1)[0]
            self.assertIn(f"getActorRoom({ACTOR}) == VAR_ROOM", case)
            self.assertRegex(case, rf"setCurrentActor\({ACTOR}\);\s+setActorLayer\({layer}\);")
            self.assertNotIn("walkActorTo(", case)
            self.assertNotIn("setActorZClip(", case)
