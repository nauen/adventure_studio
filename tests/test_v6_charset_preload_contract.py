"""Authoring contract: prepare an alternative font without choosing it."""
import unittest

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields

KIND = "Alternative Spielschrift vorladen"


class TextCharsetPreloadContract(unittest.TestCase):
    def test_preload_and_show_text_does_not_change_the_active_charset(self):
        raw = canonical_json(GameDocument("FontWarmup", (scrolling_fixture(), destination_fixture())))
        raw = append_sequence_step(raw, "Harbor", "Door", "Push", KIND,
                                   None, None, None, None)
        raw = append_sequence_step(raw, "Harbor", "Door", "Push", "Raummeldung anzeigen",
                                   None, None, None, None, subtitle="CHECK")
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, "Harbor|Door|Push", 0)[0], KIND)
        room = doc.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes, room)
        self.assertLess(source.index("loadCharset(ResRoom::ASAlternateCharset);"), source.index('print("CHECK");'))
        self.assertNotIn("initCharset(ResRoom::ASAlternateCharset);", source)


if __name__ == "__main__":
    unittest.main()
