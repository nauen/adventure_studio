"""One project-wide action-bar edit persists and reaches native verb names."""
import unittest
from dataclasses import replace
from adventure_studio.scumm_project import parse_document, canonical_json
from adventure_studio.scumm_verb_presentation import install_classic_action_labels
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project
from examples.build_lighthouse_chapter import chapter_story

class ClassicActionLabelTest(unittest.TestCase):
    def test_project_start_labels_roundtrip(self):
        story = chapter_story()
        native = parse_document(compose_story_project(story))
        authored = replace(native, classic_action_labels=(("WalkTo", "Geh zu"), ("Give", "Gib")))
        saved = canonical_studio_project(story, canonical_json(authored))
        _, opened = parse_studio_project(saved)
        self.assertEqual(parse_document(opened).classic_action_labels, authored.classic_action_labels)
        self.assertEqual(parse_document(opened).rooms, native.rooms)


    def test_native_slot_name_preserves_key_and_position(self):
        source = '        setCurrentVerb(Give);\n        initVerb();\n        setVerbName("Give");\n        setVerbKey(103);\n'
        self.assertEqual(install_classic_action_labels(source, (("Give", "Gib"),)),
                         source.replace('"Give"', '"Gib"'))
        self.assertEqual(install_classic_action_labels(source, ()), source)
