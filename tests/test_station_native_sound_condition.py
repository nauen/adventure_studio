"""Station's new Pull paths read sound state without shadow variables."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, replace_sequence_step,
    sequence_choices, sequence_condition_fields, set_sequence_condition,
)


SOUND = "EvacuationSignal"
OPERAND = f"native:sound-active:{SOUND}"
START = "Airlock|WindowPanel|Pull"
CHECK = "Airlock|HatchPanel|Pull"


def author_trial(raw):
    raw = append_sequence_step(raw, "Airlock", "WindowPanel", "Pull", "Sound starten",
                               None, None, SOUND, None)
    raw = append_sequence_step(raw, "Airlock", "HatchPanel", "Pull", "Objektzustand setzen",
                               None, None, "WindowPanel", 1)
    raw = set_sequence_condition(raw, CHECK, OPERAND, 0)
    quiet = f"{CHECK}|{OPERAND}|0"
    raw = duplicate_sequence_variant(raw, quiet, OPERAND, 1)
    return replace_sequence_step(raw, f"{CHECK}|{OPERAND}|1", 0, "Objektzustand setzen",
                                 None, None, "WindowPanel", 2)


class NativeSoundConditionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.studio = author_project(EXAMPLE.read_text(), Path(work))
        cls.story, cls.raw = parse_studio_project(cls.studio)

    def test_exact_old_project_and_new_author_path(self):
        self.assertEqual(sha256(self.studio.encode()).hexdigest(),
                         "ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c")
        raw = author_trial(self.raw)
        saved = canonical_studio_project(self.story, raw)
        story, reopened = parse_studio_project(saved)
        self.assertEqual(story, self.story)
        before, after = map(parse_document, (self.raw, reopened))
        added = tuple(item for item in after.interaction_sequences if item not in before.interaction_sequences)
        self.assertEqual(len(added), 3)
        self.assertEqual(replace(after, interaction_sequences=tuple(item for item in after.interaction_sequences
                                                                   if item not in added)), before)
        self.assertEqual({(g["condition_native"]["subject"], g["condition_native"]["want"])
                          for g in json.loads(reopened)["interaction_sequences"] if "condition_native" in g},
                         {(SOUND, True), (SOUND, False)})
        for want in (0, 1):
            identity = f"{CHECK}|{OPERAND}|{want}"
            self.assertIn(identity, {key for _, key in sequence_choices(reopened)})
            self.assertEqual(sequence_condition_fields(reopened, identity), (OPERAND, want))
        airlock = next(room for room in after.rooms if room.name == "Airlock")
        source = inject_interaction_sequences(scummc_room_source(airlock), airlock.name,
                                              after.interaction_sequences, after.actors, after.costumes,
                                              airlock, (*after.sound_assets, *after.device_sound_assets))
        self.assertIn(f"if(isSoundRunning({SOUND}) == 0)", source)
        self.assertIn(f"if(isSoundRunning({SOUND}) != 0)", source)
        self.assertIn(f"startSound({SOUND});", source)
        self.assertNotIn("ASVar_" + SOUND, source)

    def test_rejects_bad_native_target_and_invalid_states(self):
        raw = author_trial(self.raw)
        identity = f"{CHECK}|{OPERAND}|0"
        for operand, state in ((OPERAND, True), (OPERAND, 2),
                               ("native:sound-active:MissingSound", 0),
                               ("native:sound-active:EvacuationSignal);stopMusic()", 0),
                               ("native:not-a-predicate:EvacuationSignal", 0)):
            with self.subTest(operand=operand, state=state), self.assertRaises(ValueError):
                set_sequence_condition(raw, identity, operand, state)
        with self.assertRaisesRegex(ValueError, "(overlapping|distinct)"):
            duplicate_sequence_variant(raw, identity, OPERAND, 0)
