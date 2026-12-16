"""Empty Professor archive choices: preserve the value or use the authored fallback."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from professor_archive_membership_fixture import source_project


class EmptyArchiveChoiceContract(unittest.TestCase):
    def test_empty_values_leave_target_alone_unless_a_fallback_is_authored(self):
        packed, _ = source_project()
        story, raw = parse_studio_project(packed)
        label = "Wert anhand einer Auswahl setzen"
        for hotspot, fallback in (("Photo", None), ("Notebook", -9)):
            raw = append_sequence_step(raw, "Office", hotspot, "LookAt", label,
                                       "var:Lesefach", None, "var:Code", fallback,
                                       subtitle="")
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        for hotspot, fallback in (("Photo", None), ("Notebook", -9)):
            seq, = (seq for seq in parse_document(reopened).interaction_sequences
                    if (seq.room, seq.hotspot_id, seq.verb) == ("Office", hotspot, "LookAt"))
            choice = seq.steps[-1]
            self.assertEqual(choice.values, ())
            self.assertEqual(choice.fallback, fallback)
        doc = parse_document(reopened)
        room = next(room for room in doc.rooms if room.name == "Office")
        source = inject_interaction_sequences(
            scummc_room_source(room), room.name, doc.interaction_sequences,
            doc.actors, doc.costumes, room, doc.sound_assets,
            inventory_rooms=doc.rooms, state_lists=doc.state_lists,
        )
        self.assertIn("ASGameVar_Code = pickOneOfDefault(ASGameVar_Lesefach - 1, [], -9);", source)
        self.assertNotIn("pickOneOf(ASGameVar_Lesefach - 1, [])", source)
