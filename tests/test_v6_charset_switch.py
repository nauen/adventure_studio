"""Normal action persistence and scoped resource declarations for v6."""
import unittest

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_charset_switch import TEXT_CHARSET_COLORS_KIND, TEXT_CHARSET_LABELS, TextCharsetColorsStep, install_charset_switch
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


class CharsetColorsTest(unittest.TestCase):
    def test_normal_action_roundtrip_and_export_order(self):
        raw = canonical_json(GameDocument("Switcher", (scrolling_fixture(), destination_fixture())))
        inks = (0, 1, 173, *range(3, 16))
        colors = TextCharsetColorsStep(inks)
        for kind, text in ((TEXT_CHARSET_LABELS["alternate"], ""),
                           (TEXT_CHARSET_COLORS_KIND, colors.text()),
                           ("Raummeldung anzeigen", "CHECK")):
            raw = append_sequence_step(raw, "Harbor", "Door", "Push", kind,
                                       None, None, None, None, subtitle=text)
        doc = parse_document(raw)
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        fields = sequence_step_fields(raw, "Harbor|Door|Push", 1)
        self.assertEqual((fields[0], fields[8]), (TEXT_CHARSET_COLORS_KIND, colors.text()))
        room = doc.rooms[0]
        code = inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors, doc.costumes, room)
        command = "setCharsetColors([0, 1, 173, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]);"
        self.assertLess(code.index("initCharset(ResRoom::ASAlternateCharset);"), code.index(command))
        self.assertLess(code.index(command), code.index('print("CHECK");'))

    def test_incomplete_or_invalid_mapping_never_reaches_scummc(self):
        for invalid in ("", "1, 2", ",".join(["255"] * 17), ",".join(["256"] * 16),
                        ",".join(["-1"] * 16), ",".join(["0.5"] * 16)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                TextCharsetColorsStep.from_text(invalid)
        with self.assertRaises(ValueError):
            TextCharsetColorsStep((True,) * 16)
