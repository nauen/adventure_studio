"""Existing editor actions express a persistent one-time room welcome."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_condition import CONTINUE_CUE_KIND
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import edit_room_cue_action, save_room_cue
from examples.build_station import EXAMPLE, author_project


class FirstRoomVisitCompositionTest(unittest.TestCase):
    def test_existing_actions_guard_and_mark_first_visit_before_visible_notice(self):
        with TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        raw, cue_id = save_room_cue(raw, "Service", None, "Erste Ankunft", start_on_entry=True)

        def append(kind, **values):
            return edit_room_cue_action(raw, "Service", cue_id, "steps", "append", kind=kind, **values)

        raw = append(CONTINUE_CUE_KIND, target_id="var:ServiceBesucht", amount=0)
        raw = append("Spielvariable setzen", target_id="var:ServiceBesucht", amount=1)
        raw = append("Raummeldung anzeigen", subtitle="FIRST ARRIVAL")
        _, saved = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(saved)
        room = next(room for room in doc.rooms if room.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes,
                                              room, doc.sound_assets, room_cues=doc.room_cues)
        cue = re.search(r"local script (ASRoomCue\w*)\(\) \{(.*?)\n    \}", source, re.S)
        self.assertIsNotNone(cue)
        body = cue[2]
        guard = body.index("unless (ASGameVar_ServiceBesucht == 0) return;")
        record = body.index("ASGameVar_ServiceBesucht = 1;")
        self.assertLess(guard, record)
        self.assertLess(record, body.index("FIRST ARRIVAL"))
        entry = source.split("local script entry()", 1)[1].split("\n    }", 1)[0]
        self.assertIn(f"if (!isScriptRunning({cue[1]})) {cue[1]}();", entry)
