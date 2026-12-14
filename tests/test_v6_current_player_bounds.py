"""Existing left alignment and right edge use the active speaker on export."""
import re
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from check_v6_current_player_speech import seed


class CurrentPlayerBoundsTest(unittest.TestCase):
    def test_roundtrip_keeps_one_bounded_ego_line_followed_by_plain_speech(self):
        story, raw = seed()
        raw = append_sequence_step(raw, "Airlock", "WindowPanel", "Open", "Gesprochene Zeile",
                                   None, None, None, None, 112, 52, "left",
                                   "Check all the airlock control panels before opening the hatch.",
                                   text_right=171)
        raw = append_sequence_step(raw, "Airlock", "WindowPanel", "Open", "Gesprochene Zeile",
                                   None, None, None, None, subtitle="Hatch clear.")
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(sequence_step_fields(reopened, "Airlock|WindowPanel|Open", 0)[5:8],
                         (112, 52, "left"))
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == "Airlock")
        seq = next(seq for seq in doc.interaction_sequences
                   if (seq.room, seq.hotspot_id, seq.verb) == ("Airlock", "WindowPanel", "Open"))
        self.assertEqual(seq.steps[0].placement.clip_right, 171)
        self.assertIsNone(seq.steps[1].placement)
        exported = inject_interaction_sequences(scummc_room_source(room), room.name,
                    (seq,), doc.actors, doc.costumes, room, doc.sound_assets)
        self.assertRegex(exported, re.compile(
            r'egoPrintBegin\(\);\s+actorPrintAt\(112,52\);\s+actorPrintLeft\(\);\s+'
            r'actorPrintClipped\(171\);\s+actorPrint\("Check all the airlock control panels[^"]*"\);\s+'
            r'waitForMessage\(\);\s+egoPrintBegin\(\);\s+egoSay\("Hatch clear\."\);'))
