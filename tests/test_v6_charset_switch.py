"""Normal action persistence and scoped resource declarations for v6."""
import unittest

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_charset_switch import TEXT_CHARSET_LABELS, install_charset_switch
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields


class CharsetSwitchTest(unittest.TestCase):
    def test_normal_actions_roundtrip_and_emit_before_text(self):
        raw = canonical_json(GameDocument("Switcher", (scrolling_fixture(), destination_fixture())))
        for kind in (TEXT_CHARSET_LABELS["alternate"], "Raummeldung anzeigen", TEXT_CHARSET_LABELS["standard"]):
            raw = append_sequence_step(raw, "Harbor", "Door", "Push", kind,
                                       None, None, None, None, subtitle="CHECK")
        doc = parse_document(raw)
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        self.assertEqual(sequence_step_fields(raw, "Harbor|Door|Push", 0)[0], TEXT_CHARSET_LABELS["alternate"])
        room = doc.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                              doc.interaction_sequences, doc.actors, doc.costumes, room)
        self.assertLess(source.index("initCharset(ResRoom::ASAlternateCharset);"), source.index('print("CHECK");'))
        self.assertLess(source.index('print("CHECK");'), source.index("initCharset(ResRoom::chtest);"))

    def test_link_adds_only_a_new_resource_and_preserves_dialog_font(self):
        body = 'room ResRoom {\n    chset dialogCharset = "vera-small.char";\n}'
        header = "room ResRoom {\n}"
        basic, decl = install_charset_switch(body, header)
        self.assertEqual(basic, body)
        self.assertIn("chset chtest;", decl)
        source, decl = install_charset_switch(body, header, alternate_filename="studio-alternate.char")
        self.assertIn('chset ASAlternateCharset = "studio-alternate.char";', source)
        self.assertIn('chset dialogCharset = "vera-small.char";', source)
        self.assertIn("chset ASAlternateCharset;", decl)
