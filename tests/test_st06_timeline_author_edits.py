"""Existing Studio action editing can back the timeline without another project model."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_cutscene_timing import cutscene_timing
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    _identity, modify_sequence_step, replace_sequence_step, sequence_step_fields,
)
from check_station_timeline_contract import EDITS, TARGET, _evacuation, check_station_timeline
from examples.build_station import EXAMPLE, author_project


class CutsceneAuthorEdits(unittest.TestCase):
    def test_existing_edit_functions_preserve_triggers_and_recompute_only_fixed_times(self):
        with TemporaryDirectory() as work:
            story, source = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        doc = parse_document(source)
        identity = _identity(next(q for q in doc.interaction_sequences
                                  if (q.room, q.hotspot_id, q.verb) == TARGET))
        baseline = json.loads(source)
        edited = source
        locations = {}
        for original, field, value in EDITS:
            index, = (i for i, step in enumerate(_evacuation(baseline)["steps"]) if step == original)
            values = list(sequence_step_fields(edited, identity, index))
            values[4 if field == "seconds" else 5] = value
            edited = replace_sequence_step(edited, identity, index, *values)
            locations[(original["type"], original[field])] = index
        story_after, reopened = parse_studio_project(canonical_studio_project(story, edited))
        self.assertEqual(story, story_after)
        check_station_timeline(baseline, json.loads(reopened))

        actions = _evacuation(json.loads(reopened))["steps"]
        timing = cutscene_timing(actions)
        self.assertEqual(timing[locations["delay_seconds", 3]].duration, 2)
        self.assertEqual(timing[locations["delay_seconds", 6]].duration, 4)
        self.assertEqual([(t.waits_for, t.duration) for t in timing if t.waits_for],
                         [(gate, None) for gate in ("wait_actor", "wait_camera", "wait_actor", "wait_camera")])

        # Verify the existing ordered action service can feed keyboard controls.
        # This is not a timeline Undo test: Undo still needs the actual UI history.
        index = locations["delay_seconds", 6]
        moved = modify_sequence_step(reopened, identity, index, "Nach oben")
        actions_moved = _evacuation(json.loads(moved))["steps"]
        self.assertEqual(actions_moved[index - 1:index + 1], actions[index - 1:index + 1][::-1])
        self.assertEqual(json.loads(modify_sequence_step(moved, identity, index - 1, "Nach unten")),
                         json.loads(reopened))
