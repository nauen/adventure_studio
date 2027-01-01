"""Room-entry and room-exit effects occupy distinct bytes of v6 screenEffect."""
import unittest


class RoomTransitionTests(unittest.TestCase):
    def module(self):
        try:
            from adventure_studio import scumm_room_transitions
        except ImportError:
            self.fail("Studio cannot express the independent v6 room transition effects")
        return scumm_room_transitions

    def test_incoming_is_low_byte_and_outgoing_is_high_byte(self):
        m = self.module()
        self.assertEqual(m.room_transition_argument(128, 129), 0x8180)
        self.assertEqual(m.room_transition_argument(133, 0), 133)
        self.assertEqual(m.room_transition_argument(0, 135), 0x8700)

    def test_scroll_is_a_native_incoming_effect_not_a_fade_out(self):
        m = self.module()
        for code in (130, 131, 132, 133):
            with self.subTest(code=code):
                self.assertEqual(m.room_transition_argument(code, 1), 256 + code)
                with self.assertRaisesRegex(ValueError, "Ausblenden"):
                    m.room_transition_argument(1, code)

    def test_known_bad_outgoing_wipe_is_rejected_for_the_stock_profile(self):
        m = self.module()
        with self.assertRaisesRegex(ValueError, "Ausblenden 2"):
            m.room_transition_argument(128, 2)
        self.assertEqual(m.room_transition_argument(128, 135), 0x8780)

    def test_zero_operand_has_its_own_meaning_and_not_a_configured_pair(self):
        m = self.module()
        with self.assertRaisesRegex(ValueError, "screenEffect"):
            m.room_transition_argument(0, 0)
        with self.assertRaises(ValueError):
            m.room_transition_argument(True, 129)
        for fail in (7, 127, 136, -1):
            with self.subTest(fail=fail), self.assertRaises(ValueError):
                m.room_transition_argument(fail, 129)


    def test_retarget_uses_v6_height_aware_default_without_changing_explicit_effects(self):
        from adventure_studio.scumm_bootstrap import retarget_upstream_bootstrap
        source = ("room Road;\nloadRoom(Road);\nlockRoom(Road);\n"
                  "screenEffect(0x0005);\nstartRoom(Road);\nscreenEffect(34305);\n")
        export = retarget_upstream_bootstrap(source, "WatchHut")
        self.assertIn("screenEffect(0x0080);\nstartRoom(WatchHut);", export)
        self.assertNotIn("screenEffect(0x0005);", export)
        self.assertIn("screenEffect(34305);", export)

    def test_choice_labels_only_offer_native_effects_for_the_selected_side(self):
        m = self.module()
        entry = dict((code, label) for label, code in m.room_transition_choices(incoming=True))
        exit_effect = dict((code, label) for label, code in m.room_transition_choices(incoming=False))
        self.assertIn("rechts", entry[130])
        self.assertIn("oben", entry[133])
        self.assertEqual(set(entry) - set(exit_effect), {2, 130, 131, 132, 133})
        self.assertIn(129, exit_effect)


class AuthoredRoomTransitionTests(unittest.TestCase):
    def make_source(self, first=(128, 129), second=(1, 134)):
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json
        from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable

        harbor, cellar = scrolling_fixture(), destination_fixture()
        raw = canonical_json(GameDocument("RoomTransitions", (harbor, cellar)))
        for incoming, outgoing in (first, second):
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Raumwechsel-Effekte einstellen",
                                       None, None, None, 1, incoming, outgoing)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Raum wechseln",
                                   None, None, cellar.name, None)
        return set_sequence_skippable(raw, "Harbor|Key|Close", True)

    def test_roundtrip_fields_and_native_skip_uses_the_last_configuration(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.studio_sequences import sequence_step_fields

        raw = self.make_source()
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        self.assertEqual(sequence_step_fields(raw, "Harbor|Key|Close", 0)[5:7], (128, 129))
        self.assertEqual(sequence_step_fields(raw, "Harbor|Key|Close", 1)[5:7], (1, 134))
        script = inject_interaction_sequences(scummc_room_source(doc.rooms[0]), "Harbor",
                                               doc.interaction_sequences, (), (), doc.rooms[0])
        normal, skip_and_terminal = script.split("} override {", 1)
        self.assertLess(normal.index("screenEffect(33152);"), normal.index("screenEffect(34305);"))
        self.assertNotIn("screenEffect(33152);", skip_and_terminal)
        self.assertLess(skip_and_terminal.index("screenEffect(34305);"),
                        skip_and_terminal.index("startRoom(Cellar);"))

    def test_invalid_loaded_pairs_are_rejected_instead_of_generating_undefined_engine_calls(self):
        from json import dumps, loads
        from adventure_studio.scumm_project import parse_document
        raw = loads(self.make_source())
        first = raw["interaction_sequences"][0]["steps"][0]
        first["outgoing"] = 130
        with self.assertRaisesRegex(ValueError, "Ausblenden"):
            parse_document(dumps(raw))
