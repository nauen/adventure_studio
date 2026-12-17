"""Authoring contract: free the no-longer-visible alternate font."""
import unittest

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable

RELEASE = "Nicht mehr benötigte Alternativschrift freigeben"
ROUTE = ("Harbor", "Door", "Push")


def add(raw, kind, message=None):
    return append_sequence_step(raw, *ROUTE, kind, None, None, None, None, subtitle=message)


class TextCharsetReleaseContract(unittest.TestCase):
    def test_release_follows_a_completed_standard_font_message(self):
        raw = canonical_json(GameDocument("ReleaseFont", (scrolling_fixture(), destination_fixture())))
        raw = add(raw, "Standard-Spielschrift verwenden")
        raw = add(raw, "Raummeldung anzeigen", "NEXT ROOM")
        raw = add(raw, RELEASE)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        self.assertEqual(sequence_step_fields(raw, "|".join(ROUTE), 2)[0], RELEASE)
        room = doc.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes, room)
        notice = source.index('print("NEXT ROOM");')
        release = source.index("nukeCharset(ResRoom::ASAlternateCharset);")
        self.assertLess(source.index("initCharset(ResRoom::chtest);"), notice)
        self.assertLess(notice, release)
        self.assertIn("waitForMessage();", source[notice:release])
        self.assertNotIn("initCharset(ResRoom::ASAlternateCharset);", source)


    def test_release_refuses_an_active_or_unconfirmed_alternate_font(self):
        raw = canonical_json(GameDocument("ReleaseFont", (scrolling_fixture(), destination_fixture())))
        alternate = add(raw, "Alternative Spielschrift verwenden")
        alternate = add(alternate, "Raummeldung anzeigen", "STILL ALTERNATE")
        standard = add(raw, "Standard-Spielschrift verwenden")
        for invalid in (raw, alternate, standard):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "feste Raummeldung"):
                add(invalid, RELEASE)
        safe = add(add(standard, "Raummeldung anzeigen", "STANDARD"), RELEASE)
        with self.assertRaisesRegex(ValueError, "nicht überspringbaren"):
            set_sequence_skippable(safe, "|".join(ROUTE), True)


if __name__ == "__main__":
    unittest.main()
