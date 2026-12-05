"""Small saved Station fixture for both states of a live background condition."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, sequence_choices, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project
import test_native_room_cue_persistence as persistence


def condition_at_status(raw):
    cue, = tuple(c for c in parse_document(raw).room_cues if c.room == "Service")
    for mode, state in (("running", 0), ("stopped", 1)):
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", "Objektzustand setzen",
                                   None, None, "StatusPanel", state)
        raw = set_sequence_condition(raw, "Service|StatusPanel|Pull", f"native:room-cue-running:{cue.id}:{mode}", 0)
    return raw


class StationRoomCueConditionFixtureTest(unittest.TestCase):
    def test_running_and_stopped_variants_keep_separate_outcomes_after_reopen(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        fixture = persistence.NativeRoomCuePersistenceTests()
        fixture.original = json.loads(raw)
        raw = json.dumps(fixture.warning_project())
        before = parse_document(raw)
        saved = canonical_studio_project(story, condition_at_status(raw))
        restored_story, native = parse_studio_project(saved)
        self.assertEqual(story, restored_story)
        doc = parse_document(native)
        self.assertEqual(doc.interaction_sequences[:-2], before.interaction_sequences)
        one, other = doc.interaction_sequences[-2:]
        self.assertEqual(one.condition_native.subject, other.condition_native.subject)
        self.assertEqual([(seq.condition_native.want, seq.steps[0].state) for seq in (one, other)],
                         [(True, 0), (False, 1)])
        labels = [label for label, _ in sequence_choices(native) if label.startswith("Service / StatusPanel / Pull")]
        self.assertTrue(any("Warnsignal läuft]" in label for label in labels))
        self.assertTrue(any("Warnsignal läuft nicht]" in label for label in labels))
        room = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(
            scummc_room_source(room), room.name, doc.interaction_sequences,
            doc.actors, doc.costumes, room, doc.sound_assets,
            inventory_rooms=doc.rooms, music_assets=doc.music_assets, room_cues=doc.room_cues,
        )
        self.assertIn("isScriptRunning(ASRoomCue0) != 0", source)
        self.assertIn("isScriptRunning(ASRoomCue0) == 0", source)
