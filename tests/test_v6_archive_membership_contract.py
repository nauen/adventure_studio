"""Professor archive membership through the standard condition editor and export."""
from functools import partial
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, sequence_choices, set_sequence_condition,
)
from professor_archive_membership_fixture import MEMBERS, OVERLAP_CASES, source_project


MEMBERSHIP = "one_of"
IDENTITY = "Office|Notebook|LookAt"


class ArchiveMembershipContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        packed, cls.list_id = source_project()
        cls.story, native = parse_studio_project(packed)
        cls.raw = append_sequence_step(native, "Office", "Notebook", "LookAt",
                                       "Raummeldung anzeigen", None, None, None, None,
                                       120, 54, subtitle="ARCHIV OFFEN")

    def primary(self, values=MEMBERS, subject="var:Code"):
        return set_sequence_condition(self.raw, IDENTITY, subject, values, MEMBERSHIP)

    def source(self, raw):
        _, restored = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(restored)
        room = next(room for room in doc.rooms if room.name == "Office")
        return inject_interaction_sequences(
            scummc_room_source(room), room.name, doc.interaction_sequences,
            doc.actors, doc.costumes, room, doc.sound_assets,
            inventory_rooms=doc.rooms, state_lists=doc.state_lists,
        )

    def test_roundtrip_uses_native_comparison_not_three_duplicate_interactions(self):
        raw = self.primary()
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(reopened)
        (selection,) = [
            seq for seq in doc.interaction_sequences
            if (seq.room, seq.hotspot_id, seq.verb) == ("Office", "Notebook", "LookAt")
        ]
        self.assertEqual(selection.condition_variable, "Code")
        self.assertEqual(selection.condition_state, MEMBERS)
        self.assertEqual(selection.condition_operator, MEMBERSHIP)
        self.assertIn("isAnyOf(ASGameVar_Code, [41,7,83])", self.source(raw))

    def test_alternatives_use_exact_members_not_min_max_or_display_text(self):
        for members, comparison, value, overlaps in OVERLAP_CASES:
            with self.subTest(members=members, comparison=comparison, value=value):
                raw = self.primary(members)
                (identity,) = [identity for label, identity in sequence_choices(raw)
                               if label.startswith("Office / Notebook / LookAt")]
                alternative = partial(duplicate_sequence_variant, raw, identity, "var:Code", value, comparison)
                if overlaps:
                    with self.assertRaisesRegex(ValueError, "overlap|distinct|überschneid"):
                        alternative()
                else:
                    self.assertIsNotNone(parse_document(alternative()))

    def test_invalid_dynamic_position_cannot_read_or_match_a_neighbour(self):
        subject = f"var:cellvar:{self.list_id}:Lesefach"
        code = self.source(self.primary((7, 0), subject))
        # The zero member is intentional. An invalid position must return false,
        # not read a default zero then run the ordinary membership comparison.
        self.assertRegex(
            code, r"ASGameVar_Lesefach >= 1 && ASGameVar_Lesefach <= 2[^\n]*\?\s*"
                  r"\(isAnyOf\([^\n]*\[7,0\]\)\)\s*:\s*0"
        )

    def test_second_and_extra_rows_reuse_the_same_comparison(self):
        raw = set_sequence_condition(
            self.raw, IDENTITY, "var:Code", -9, "!=",
            second_target="var:Code", second_value=MEMBERS, second_operator=MEMBERSHIP,
            additional_conditions=(("or", "var:Lesefach", MEMBERSHIP, (1,)),),
        )
        generated = self.source(raw)
        self.assertIn("isAnyOf(ASGameVar_Code, [41,7,83])", generated)
        self.assertRegex(generated, r"\|\|[^\n]*isAnyOf\(ASGameVar_Lesefach, \[1\]\)")

    def test_empty_membership_is_never_an_overlapping_alternative(self):
        raw = self.primary(())
        (identity,) = [identity for label, identity in sequence_choices(raw)
                       if label.startswith("Office / Notebook / LookAt")]
        both = duplicate_sequence_variant(raw, identity, "var:Code", 7, "==")
        self.assertIn("isAnyOf(ASGameVar_Code, [])", self.source(both))
        self.assertEqual(len([s for s in parse_document(both).interaction_sequences
                              if (s.room, s.hotspot_id, s.verb) == ("Office", "Notebook", "LookAt")]), 2)

    def test_talk_and_walk_create_the_first_guard_and_step_together(self):
        for hotspot, verb in (("Assistant", "TalkTo"), ("Door", "WalkTo")):
            with self.subTest(verb=verb):
                raw = append_sequence_step(self.raw, "Office", hotspot, verb,
                                           "Raummeldung anzeigen", None, None, None, None,
                                           180, 20, subtitle="ARCHIV OFFEN",
                                           condition_target="var:Code", condition_state=MEMBERS,
                                           condition_operator=MEMBERSHIP)
                doc = parse_document(raw)
                seq, = (seq for seq in doc.interaction_sequences
                        if (seq.room, seq.hotspot_id, seq.verb) == ("Office", hotspot, verb))
                self.assertEqual((seq.condition_operator, seq.condition_state), (MEMBERSHIP, MEMBERS))
                self.assertIn("isAnyOf(ASGameVar_Code, [41,7,83])", self.source(raw))

    def test_only_the_proven_native_cap_and_signed_values(self):
        self.assertIn("isAnyOf(ASGameVar_Code", self.source(self.primary(tuple(range(100)))))
        for values in (tuple(range(101)), (True,), (32768,), (-32769,), (1.5,)):
            with self.subTest(values=values[-2:]), self.assertRaises(ValueError):
                self.primary(values)
