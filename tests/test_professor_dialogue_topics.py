"""Existing Professor conversation keeps its legacy IDs when a new topic joins it."""
from dataclasses import replace
from pathlib import Path
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.story import Dialogue, DialogueNode
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "professor_story.json"
ASSISTANT = "Assistant"


def office_for(story):
    return next(room for room in compile_story_to_scumm(story).rooms if room.name == "Office")


class ProfessorDialogueTopicsTest(unittest.TestCase):
    def test_existing_assistant_dialogue_is_preserved_when_adding_a_second_topic(self):
        story = parse_story_document(EXAMPLE.read_text())
        old_office = office_for(story)
        original = next(rule for rule in old_office.talk_rules if rule.speaker_id == ASSISTANT)
        updated = replace(story, dialogues=(*story.dialogues, Dialogue("LabNotesTalk", "Office", "LabNotesEntry")),
                          dialogue_nodes=(*story.dialogue_nodes, DialogueNode(
                              "LabNotesEntry", "LabNotesTalk", ASSISTANT, "The blue folder holds my notes.")))
        reopened = parse_story_document(canonical_story_json(updated))
        self.assertEqual(reopened, updated)
        office = office_for(reopened)
        rules = [rule for rule in office.talk_rules if rule.speaker_id == ASSISTANT]
        self.assertEqual(len(rules), 1)
        rule = rules[0]
        self.assertEqual(rule.opening_lines, original.opening_lines)
        self.assertEqual(rule.choices[:len(original.choices)], original.choices)
        self.assertEqual(rule.choices[-1].reply_lines, ("The blue folder holds my notes.",))
        emitted = scummc_room_source(office)
        self.assertIn("The blue folder holds my notes.", emitted)

    def test_normal_authoring_adds_inventory_gated_topic_without_touching_existing_choices(self):
        from adventure_studio.studio_service import save_dialogue_topic
        raw = EXAMPLE.read_text()
        result = save_dialogue_topic(raw, "Greeting", "Lab notes", "The blue folder holds my notes.", ["Notebook"])
        story = parse_story_document(raw)
        saved = parse_story_document(result.story_json)
        self.assertEqual(story.dialogue_choices, saved.dialogue_choices)
        self.assertEqual(story.dialogue_nodes, saved.dialogue_nodes[:-1])
        new_topic = saved.dialogues[-1]
        self.assertEqual((new_topic.topic_title, new_topic.requires_inventory), ("Lab notes", ("Notebook",)))
        office = office_for(saved)
        rule = next(rule for rule in office.talk_rules if rule.speaker_id == ASSISTANT)
        topic = rule.choices[-1]
        self.assertEqual((topic.caption, topic.reply_lines, topic.requires_inventory),
                         ("Lab notes", ("The blue folder holds my notes.",), ("Notebook",)))
        source = scummc_room_source(office)
        self.assertIn(f"if(getObjectOwner(Notebook) == VAR_EGO) setObjectState({topic.object_id},1);", source)
        self.assertNotIn(f"\n            setObjectState({topic.object_id},1);", source)
        self.assertEqual(canonical_story_json(saved), result.story_json)
        revised = save_dialogue_topic(result.story_json, new_topic.entry_node_id, "Official records",
                                     "The red folder holds my notes.", [])
        restored = parse_story_document(revised.story_json)
        self.assertEqual(len(restored.dialogues), len(saved.dialogues))
        self.assertEqual(restored.dialogues[-1].id, new_topic.id)
        self.assertEqual(restored.dialogues[-1].topic_title, "Official records")
        self.assertEqual(restored.dialogue_nodes[-1].text, "The red folder holds my notes.")
        self.assertFalse(restored.dialogues[-1].requires_inventory)
