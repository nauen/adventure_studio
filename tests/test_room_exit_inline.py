"""Proposed contract: a departing room can perform an immediate local edit."""
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
import re

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue


def initial():
    with TemporaryDirectory() as work:
        return parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))


def source_for(document, identifier):
    room = next(item for item in document.rooms if item.name == identifier)
    return inject_interaction_sequences(scummc_room_source(room), identifier,
        document.interaction_sequences, document.actors, document.costumes, room, document.sound_assets,
        inventory_rooms=document.rooms, room_cues=document.room_cues)


class InlineRoomExitContract(TestCase):
    def test_sets_a_local_object_before_leaving_the_room(self):
        story, raw = initial()
        raw, cue = save_room_cue(raw, "Service", None, "Statuspult beim Verlassen zurücksetzen",
                                 scope="room", start_on_exit=True)
        raw = edit_room_cue_action(raw, "Service", cue, "steps", "append",
                                   kind="Objektzustand setzen", target_id="StatusPanel", amount=0)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        departure = "    local script exit() {\n"
        source = source_for(doc, "Service")
        body = source.split(departure, 1)[1].split("\n    }\n", 1)[0]
        starters = re.findall(r"if \(!isScriptRunning\((ASRoomCue\d+)\)\) \1\(\);", body)
        self.assertEqual(len(starters), 1)
        local = source.split(f"local script {starters[0]}() {{", 1)[1].split("\n    }", 1)[0]
        self.assertIn("setObjectState(StatusPanel,0);", local)
        self.assertNotIn("setObjectState(StatusPanel,0);", source_for(doc, "Control"))
        self.assertNotIn("delaySeconds", local)

    def test_cannot_pause_a_departure_that_unloads_the_room(self):
        _, raw = initial()
        raw, cue = save_room_cue(raw, "Service", None, "Sofort beim Verlassen",
                                 scope="room", start_on_exit=True)
        with self.assertRaisesRegex(ValueError, "beim Verlassen|sofort"):
            edit_room_cue_action(raw, "Service", cue, "steps", "append", kind="Warten", amount=1)
