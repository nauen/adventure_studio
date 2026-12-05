"""Small fixture for a repeatable native start without weakening Station's story."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import ROOM_CUE_START, append_sequence_step, edit_room_cue_action
from examples.build_station import EXAMPLE, author_project
import test_native_room_cue_persistence as persistence


def repeatable_warning(raw):
    doc = parse_document(raw)
    cue, = tuple(cue for cue in doc.room_cues if cue.room == "Service")
    # Only an actual new execution clears the old completion marker. A
    # duplicate click on the existing instance must not clear or reschedule it.
    raw = edit_room_cue_action(raw, "Service", cue.id, "steps", "append",
                              kind="Raumfarbe setzen", amount=9, subtitle="#27313e")
    final_index = len(cue.steps)
    for position in range(final_index, 0, -1):
        raw = edit_room_cue_action(raw, "Service", cue.id, "steps", "up", position)
    raw = edit_room_cue_action(raw, "Service", cue.id, "steps", "append",
                              kind="Objektzustand setzen", target_id="AlarmPanel", amount=0)
    for position in range(len(cue.steps) + 1, 1, -1):
        raw = edit_room_cue_action(raw, "Service", cue.id, "steps", "up", position)
    raw = append_sequence_step(raw, "Service", "AlarmPanel", "Pull", ROOM_CUE_START,
                               None, None, cue.id, None)
    # A distinct visible acknowledgment proves the second input actually
    # ran while the first started instance was still live.
    raw = append_sequence_step(raw, "Service", "StatusPanel", "Pull", "Objektzustand setzen",
                               None, None, "StatusPanel", 0)
    return append_sequence_step(raw, "Service", "StatusPanel", "Pull", ROOM_CUE_START,
                                None, None, cue.id, None)


class RepeatFixtureTests(unittest.TestCase):
    def test_pull_can_be_repeated_without_changing_original_push_or_stop(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        fixture = persistence.NativeRoomCuePersistenceTests()
        fixture.original = json.loads(raw)
        project = fixture.warning_project()
        project["room_cues"][0]["steps"].append(
            dict(type="room_color", index=9, red=222, green=80, blue=170))
        raw = json.dumps(project)
        before = parse_document(raw)
        saved = canonical_studio_project(story, repeatable_warning(raw))
        same_story, native = parse_studio_project(saved)
        self.assertEqual(story, same_story)
        after = parse_document(native)
        self.assertEqual(after.interaction_sequences[:-2], before.interaction_sequences)
        trigger, acknowledgment = after.interaction_sequences[-2:]
        self.assertEqual((acknowledgment.hotspot_id, acknowledgment.verb), ("StatusPanel", "Pull"))
        self.assertEqual(acknowledgment.steps[0].hotspot_id, "StatusPanel")
        self.assertEqual(acknowledgment.steps[1].cue_id, before.room_cues[0].id)
        self.assertEqual((trigger.room, trigger.hotspot_id, trigger.verb), ("Service", "AlarmPanel", "Pull"))
        self.assertEqual(trigger.steps[0].cue_id, before.room_cues[0].id)
        first, second, *original = after.room_cues[0].steps
        self.assertEqual((first.index, first.red, first.green, first.blue), (9, 39, 49, 62))
        self.assertEqual((second.hotspot_id, second.state), ("AlarmPanel", 0))
        self.assertEqual(tuple(original), before.room_cues[0].steps)
        self.assertEqual(after.room_cues[0].on_cancel, before.room_cues[0].on_cancel)
