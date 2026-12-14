"""A room warning in a background cue has no interactivity precondition."""
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    ROOM_CUE_START, append_selected_sequence_step, edit_room_cue_action, save_room_cue, sequence_choices,
)
from examples.build_station import EXAMPLE, author_project

ROOM = "Service"
WARNING = "Hauptleitung noch nicht bereit."


class RoomCueNoticeTest(TestCase):
    def test_existing_background_editor_saves_a_delayed_warning_into_the_real_room_script(self):
        # Use the same Station project and same regular editor services as the
        # named alarms. The browser test must still author the step itself.
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, alarm = save_room_cue(raw, ROOM, None, "Wartungshinweis")
        raw = edit_room_cue_action(raw, ROOM, alarm, "steps", "append", kind="Warten", amount=2)
        raw = edit_room_cue_action(raw, ROOM, alarm, "steps", "append", kind=ROOM_NOTICE_KIND, subtitle=WARNING)
        identity = next(value for label, value in sequence_choices(raw)
                        if label.startswith("Service / AlarmPanel / Push"))
        raw = append_selected_sequence_step(raw, identity, ROOM_CUE_START, None, None, alarm, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), room.name,
                                                doc.interaction_sequences, doc.actors, doc.costumes,
                                                room, doc.sound_assets, inventory_rooms=doc.rooms,
                                                room_cues=doc.room_cues)
        routine = re.search(r"local script ASRoomCue\w*\(\)", emitted)
        self.assertIsNotNone(routine)
        body = emitted[routine.end():].split("\n    }", 1)[0]
        self.assertRegex(body, r'delaySeconds\(2\);\s+printBegin\(\);\s+print\("Hauptleitung noch nicht bereit\."\);')
