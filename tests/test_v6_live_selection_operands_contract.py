"""Plan-only red contract for current game values within an ordinary choice list.

These checks build on the archive-membership author path. Keep them on the
planning branch until the editor, saved data, and stock runtime prove the path.
"""
from functools import partial
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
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
