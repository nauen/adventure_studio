"""RED specification: remove placed foreign art without deleting the original."""
from unittest import TestCase

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from station_room_membership_scenario import membership_fixture, PANEL
from test_reusable_room_prop import NAME, ROOM, TARGET


class RemovePlacedRoomPropContract(TestCase):
    def test_remove_targets_the_existing_foreign_resource_without_editing_its_source(self):
        story, _, original = membership_fixture()
        prior = parse_document(compose_story_project(story, original))
        updated = append_sequence_step(original, ROOM, PANEL, "Pull", "Eingesetzte Requisite entfernen",
                                       None, None, TARGET, None)
        document = parse_document(compose_story_project(story, updated))
        self.assertEqual(parse_document(canonical_json(document)), document)
        self.assertEqual(prior.rooms, document.rooms)
        step = next(s.steps[-1] for s in document.interaction_sequences
                    if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Pull"))
        self.assertEqual(step.target, TARGET)
        for not_placed in (NAME, "Control::Unknown"):
            with self.assertRaises(ValueError):
                append_sequence_step(original, ROOM, PANEL, "Pull", "Eingesetzte Requisite entfernen",
                                     None, None, not_placed, None)

    def test_native_removal_checks_presence_redraws_and_preserves_order_on_escape(self):
        from dataclasses import replace

        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences

        story, _, original = membership_fixture()
        raw = append_sequence_step(original, ROOM, PANEL, "Pull", "Eingesetzte Requisite entfernen",
                                   None, None, TARGET, None)
        document = parse_document(compose_story_project(story, raw))
        room = next(item for item in document.rooms if item.name == ROOM)
        sequences = tuple(replace(seq, skippable=True) if (seq.room, seq.hotspot_id, seq.verb) ==
                          (ROOM, PANEL, "Pull") else seq for seq in document.interaction_sequences)
        output = inject_interaction_sequences(scummc_room_source(room), ROOM, sequences,
                                             document.actors, document.costumes, room,
                                             inventory_rooms=document.rooms)
        redraw = f"setObjectState({TARGET},getObjectState({TARGET}));"
        remove = f"nukeFlObjects(0,{TARGET},{TARGET});"
        self.assertIn(f"object {TARGET};", output)
        self.assertEqual(output.count(remove), 2)
        for part in output.split(remove)[:-1]:
            self.assertTrue(part.rstrip().endswith(redraw))
        self.assertIn(f"if (ResRoom::ASRoomObjectLoaded({TARGET}))", output)
        self.assertIn("ASCommittedSteps < 1", output)
