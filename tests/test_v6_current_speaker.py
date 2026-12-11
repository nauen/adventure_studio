"""The regular Studio speaker choice can follow the live player, not a fixed hero."""
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
from check_v6_player_switch import seed


class CurrentSpeakerContract(TestCase):
    def test_same_saved_interaction_uses_live_player_for_thought_and_spoken_line(self):
        story, raw = seed()
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close",
                                   "Spielfigur wechseln", "SpeakerPilot", None, None, None)
        interaction = ("Airlock", "WindowPanel", "Pull")
        steps = (("Gedanken einer Figur anzeigen", "I should check the airlock."),
                 ("Gesprochene Zeile", "Ready at the panel."))
        for kind, text in steps:
            raw = append_sequence_step(raw, *interaction, kind, None, None, None, None,
                                       subtitle=text)
        original_story, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, original_story)
        key = "|".join(interaction)
        for i, (kind, text) in enumerate(steps):
            fields = sequence_step_fields(reopened, key, i)
            self.assertEqual((fields[0], fields[1], fields[8]), (kind, None, text))
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == interaction[0])
        source = inject_interaction_sequences(
            scummc_room_source(room), room.name, doc.interaction_sequences,
            doc.actors, doc.costumes, room, doc.sound_assets, inventory_rooms=doc.rooms)
        self.assertRegex(source, r'egoPrintBegin\(\);\s+actorPrintOverhead\(\);\s+'
                                 r'actorPrintMumble\(\);\s+actorPrint\("I should check the airlock\."\);')
        self.assertIn('egoSay("Ready at the panel.");', source)
        self.assertNotIn('actorSay(SpeakerPilot,"Ready at the panel.");', source)
