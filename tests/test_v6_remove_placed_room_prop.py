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
