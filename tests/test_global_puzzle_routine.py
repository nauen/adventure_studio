"""One authored puzzle routine must be referenceable from either room."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, edit_room_cue_action, save_room_cue


class GlobalPuzzleRoutineTest(unittest.TestCase):
    def test_existing_author_picks_one_game_wide_routine_in_two_rooms(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        doc = parse_document(raw)
        local_room = next(room for room in doc.rooms if room.name == "Service")
        other_room = next(room for room in doc.rooms if room.name == "Control")
        target_a, target_b = (room.hotspots[0].id for room in (local_room, other_room))
        raw, cue = save_room_cue(raw, local_room.name, None, "Wartungsdiagnose", scope="game")
        raw = edit_room_cue_action(raw, local_room.name, cue, "steps", "append",
                                   kind="Spielvariable setzen", target_id="var:Diagnose", amount=2)
        for room, target in ((local_room.name, target_a), (other_room.name, target_b)):
            raw = append_sequence_step(raw, room, target, "Pull", "Hintergrundablauf starten",
                                       None, None, cue, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        self.assertEqual(len([x for x in doc.room_cues if x.id == cue]), 1)
        self.assertEqual({x.room for x in doc.interaction_sequences if
                          any(getattr(step, "cue_id", None) == cue for step in x.steps)},
                         {"Service", "Control"})
