"""One named background cue owns its normal and interrupted puzzle states."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue


class RoomCuePuzzleStateTest(unittest.TestCase):
    def test_room_cue_sets_a_variable_on_finish_and_on_cancel(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, cue = save_room_cue(raw, "Service", None, "Wartungsdiagnose")
        for section, kind, value in (("steps", "Spielvariable setzen", 1),
                                     ("steps", "Warten", 3),
                                     ("steps", "Spielvariable setzen", 2),
                                     ("on_cancel", "Spielvariable setzen", -1)):
            raw = edit_room_cue_action(raw, "Service", cue, section, "append",
                                       kind=kind, target_id="var:Diagnose", amount=value)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        self.assertIn("Diagnose", game_variable_names(doc))
        room = next(item for item in doc.rooms if item.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                              doc.actors, doc.costumes, room, doc.sound_assets,
                                              inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertRegex(source, r"ASGameVar_Diagnose = 1;\s+delaySeconds\(3\);\s+ASGameVar_Diagnose = 2;")
        exit_body = source.split("local script exit()", 1)[1]
        self.assertRegex(exit_body, r"stopScript\(ASRoomCue\w+\);\s+ASGameVar_Diagnose = -1;")
