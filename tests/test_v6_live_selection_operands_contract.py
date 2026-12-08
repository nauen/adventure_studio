"""Use existing game values in ordinary archive comparisons and selections."""
from functools import partial
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_membership import choices_text, membership_text
from adventure_studio.scumm_project import SelectGameValueStep, game_variable_names, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_choices, set_sequence_condition,
)
from professor_archive_membership_fixture import source_project


IDENTITY = "Office|Notebook|LookAt"


class LiveArchiveMemberContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        packed, cls.list_id = source_project()
        cls.story, raw = parse_studio_project(packed)
        cls.raw = append_sequence_step(raw, "Office", "Notebook", "LookAt",
                                       "Raummeldung anzeigen", None, None, None, None,
                                       180, 20, subtitle="ARCHIV OFFEN")

    def roundtrip(self, raw):
        _, restored = parse_studio_project(canonical_studio_project(self.story, raw))
        return parse_document(restored)

    def generated(self, doc):
        room = next(room for room in doc.rooms if room.name == "Office")
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            doc.interaction_sequences, doc.actors, doc.costumes,
                                            room, doc.sound_assets, inventory_rooms=doc.rooms,
                                            state_lists=doc.state_lists)

    def test_existing_game_value_remains_a_live_member_after_reopen(self):
        raw = set_sequence_condition(self.raw, IDENTITY, "var:Code", (41, "var:Lesefach"), "one_of")
        doc = self.roundtrip(raw)
        sequence, = (seq for seq in doc.interaction_sequences
                     if (seq.room, seq.hotspot_id, seq.verb) == ("Office", "Notebook", "LookAt"))
        self.assertEqual(sequence.condition_state, (41, "var:Lesefach"))
        # The exporter must read the live value, not freeze current state
        # while the player picks a code or silently fall back to literal zero.
        self.assertIn("isAnyOf(ASGameVar_Code, [41,ASGameVar_Lesefach])", self.generated(doc))

    def test_invalid_reference_cannot_become_emitted_source(self):
        with self.assertRaises(ValueError):
            set_sequence_condition(self.raw, IDENTITY, "var:Code", ("var:NotDeclared:",), "one_of")

    def test_membership_is_not_assumed_disjoint_when_a_live_value_may_change(self):
        raw = set_sequence_condition(self.raw, IDENTITY, "var:Code", (41, "var:Lesefach"), "one_of")
        identity, = [identity for label, identity in sequence_choices(raw)
                     if label.startswith("Office / Notebook / LookAt")]
        add = partial(duplicate_sequence_variant, raw, identity, "var:Code", 12, "==")
        with self.assertRaisesRegex(ValueError, "overlap|distinct|überschneid"):
            add()

    def test_invalid_right_slot_is_not_substituted_with_literal_zero(self):
        member = f"var:cellvar:{self.list_id}:Lesefach"
        raw = set_sequence_condition(self.raw, IDENTITY, "var:Code", (41, member), "one_of")
        source = self.generated(self.roundtrip(raw))
        self.assertRegex(source, r"ASGameVar_Lesefach >= 1 && ASGameVar_Lesefach <= 2[^\n]*\?")
        self.assertIn("isAnyOf(ASGameVar_Code, [41])", source)
        # Native exact-status replay is the actual oracle: invalid slot with
        # Code=0 must be false, invalid slot with Code=41 must still be true.


    def test_selection_reuses_ordered_live_members_and_a_live_fallback(self):
        raw = append_sequence_step(self.raw, "Office", "Photo", "LookAt",
                                   "Wert anhand einer Auswahl setzen", "var:Lesefach", None, "var:Code",
                                   "var:CurrentFallback", subtitle=(41, "var:CurrentCode", 83))
        doc = self.roundtrip(raw)
        sequence, = (seq for seq in doc.interaction_sequences if
                     (seq.room, seq.hotspot_id, seq.verb) == ("Office", "Photo", "LookAt"))
        self.assertEqual(sequence.steps, (SelectGameValueStep(
            "Code", "Lesefach", (41, "var:CurrentCode", 83), "var:CurrentFallback"),))
        self.assertIn("ASGameVar_Code = pickOneOfDefault(ASGameVar_Lesefach - 1, [41,ASGameVar_CurrentCode,83], ASGameVar_CurrentFallback);",
                      self.generated(doc))
        self.assertTrue({"CurrentCode", "CurrentFallback"}.issubset(game_variable_names(doc)))

    def test_unselected_bad_slot_cannot_prevent_selection_of_another_member(self):
        slot = f"var:cellvar:{self.list_id}:CurrentRight"
        for fallback in (None, -9, slot):
            with self.subTest(fallback=fallback):
                raw = append_sequence_step(self.raw, "Office", "Photo", "LookAt",
                                           "Wert anhand einer Auswahl setzen", "var:Lesefach", None, "var:Code",
                                           fallback, subtitle=(41, slot, 83))
                source = self.generated(self.roundtrip(raw))
                bounds = "ASGameVar_CurrentRight >= 1 && ASGameVar_CurrentRight <= 2"
                self.assertIn(f"(ASGameVar_Lesefach == 2 && !({bounds}))", source)
                self.assertRegex(source, r"pickOneOf\(ASGameVar_Lesefach - 1, \[41,\(\(.+?\) \? \(.+?\) : 0\),83\]\)")
                if fallback is None:
                    self.assertNotIn("pickOneOfDefault", source)
                elif isinstance(fallback, str):
                    self.assertRegex(source, r"if \(ASGameVar_CurrentRight >= 1 && ASGameVar_CurrentRight <= 2\) \{ ASGameVar_Code = ASStateList")

    def test_friendly_picked_labels_roundtrip_without_accepting_script_or_bare_names(self):
        choices = (("Variable: Lesefach", "var:Lesefach"),
                   ("Werteliste: A\nB · Platz 1", f"var:cell:{self.list_id}:1"))
        entries = (41, choices[1][1], -7, choices[0][1], 0)
        text = choices_text(entries, choices)
        self.assertEqual(membership_text(text, choices), entries)
        for not_authored in ("var:Lesefach", "Lesefach", "getRandomNumber(7)"):
            with self.subTest(not_authored=not_authored), self.assertRaises(ValueError):
                membership_text(not_authored, choices)

    def test_single_live_reference_and_its_inequality_remain_disjoint(self):
        guarded = set_sequence_condition(self.raw, IDENTITY, "var:Code", ("var:Lesefach",), "one_of")
        identity, = [identity for label, identity in sequence_choices(guarded)
                     if label.startswith("Office / Notebook / LookAt")]
        raw = duplicate_sequence_variant(guarded, identity, "var:Code", "var:Lesefach", "!=")
        self.assertEqual(len([s for s in parse_document(raw).interaction_sequences
                              if (s.room, s.hotspot_id, s.verb) == ("Office", "Notebook", "LookAt")]), 2)
