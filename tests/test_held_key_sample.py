from unittest import TestCase

from adventure_studio.scumm_held_key import HELD_KEY_NAMES, HeldKeySample


class HeldKeySampleTest(TestCase):
    def test_named_choices_keep_legacy_navigation_aliases(self):
        self.assertEqual(HeldKeySample("Held", HELD_KEY_NAMES["A (klein)"]).scummc(), "getKeyState(97)")
        self.assertEqual(HeldKeySample("Held", HELD_KEY_NAMES["A (groß)"]).scummc(), "getKeyState(65)")
        self.assertEqual(HELD_KEY_NAMES["Pfeil links / 4"], 331)
        self.assertEqual(HELD_KEY_NAMES["Einfügen / Nummernblock 7"], 327)
        self.assertNotIn("Pos1", HELD_KEY_NAMES)

    def test_invalid_operands_are_rejected_before_script_generation(self):
        for value in (True, -1, 512, "a"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                HeldKeySample("Held", value)
        self.assertTrue(all(0 <= code < 512 for code in HELD_KEY_NAMES.values()))

    def test_existing_interaction_form_stores_and_links_a_named_held_key(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_held_key import HELD_KEY_ACTION
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields
        from station_held_key_scenario import KEY, PANEL, ROOM, VALUE, seed

        story, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", HELD_KEY_ACTION, KEY, None, "var:" + VALUE, None)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        fields = sequence_step_fields(reopened, f"{ROOM}|{PANEL}|Open", 1)
        self.assertEqual((fields[0], fields[1], fields[3]), (HELD_KEY_ACTION, KEY, "var:" + VALUE))
        doc = parse_document(reopened)
        room = next(item for item in doc.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        self.assertIn(f"ASGameVar_{VALUE} = getKeyState(65);", emitted)
