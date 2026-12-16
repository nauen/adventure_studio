"""A new topic must not destroy an existing NPC's native fallback or guard."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_service import save_dialogue_topic
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    compose_story_project, dialogue_animation_lines, dialogue_voice_lines,
)
from adventure_studio.story_localization import story_text_inventory


class ProfessorTopicLinearCompatibility(unittest.TestCase):
    def test_archivist_keeps_his_preexisting_guarded_talkto(self):
        with TemporaryDirectory() as work:
            story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        initial = parse_document(native)
        guard = next(item for item in initial.interaction_sequences
                     if (item.room, item.hotspot_id, item.verb) == ("Archive", "Archivist", "TalkTo"))
        revised = save_dialogue_topic(story, "ArchivistGreeting", "Archival records",
                                     "Read the initials on the archive card.", ["ArchiveCard"]).story_json
        exported = compose_story_project(revised, native)
        combined = parse_document(exported)
        self.assertIn(guard, combined.interaction_sequences)
        archive = next(room for room in combined.rooms if room.name == "Archive")
        rule = next(rule for rule in archive.talk_rules if rule.speaker_id == "Archivist")
        self.assertEqual(rule.opening_lines, ("Hier ist die Archivkarte.",))
        self.assertTrue(rule.choices)
        key = "room.archive.object.archivist.talk.0"
        self.assertIn(key, dict((identity, label) for label, identity in dialogue_animation_lines(native)))
        self.assertIn(key, dict((identity, label) for label, identity in dialogue_animation_lines(exported)))
        self.assertIn(key, dict((identity, label) for label, identity in dialogue_voice_lines(exported)))
        self.assertEqual(story_text_inventory(combined)[key], story_text_inventory(initial)[key])
        self.assertTrue(rule.legacy_opening_keys)

        code = inject_interaction_sequences(scummc_room_source(archive), archive.name,
                                            combined.interaction_sequences, combined.actors,
                                            combined.costumes, archive, inventory_rooms=combined.rooms)
        archivist = code.split("object Archivist {", 1)[1].split("    object ", 1)[0]
        self.assertIn("ASGameVar_ArchiveHint == 1", archivist)
        self.assertLess(archivist.index(f"setObjectState({rule.choices[-1].object_id},0);"),
                        archivist.index("Die Akten fuehren ins Labor."))
        self.assertIn(f"setObjectState({rule.choices[-1].object_id},1);", archivist)
