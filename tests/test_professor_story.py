"""PF01: notebook possession unlocks a genuine native dialogue choice."""
import unittest
from dataclasses import replace
from pathlib import Path

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from adventure_studio.story import validate_story
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "professor_story.json"


class ProfessorStoryTests(unittest.TestCase):
    def test_notebook_unlocks_only_the_guarded_dialogue_option(self):
        story = parse_story_document(EXAMPLE.read_text(encoding="utf-8"))
        raw = canonical_story_json(story)
        self.assertEqual(parse_story_document(raw), story)
        self.assertNotIn('"requires_inventory":[]', raw)
        for invalid in (("Missing",), ("Notebook", "Notebook")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_story(replace(story, dialogue_choices=(
                    story.dialogue_choices[0],
                    replace(story.dialogue_choices[1], requires_inventory=invalid))))
        native = compose_story_project(raw)
        saved = canonical_studio_project(raw, native)
        restored_story, restored_native = parse_studio_project(saved)
        composed = compose_story_project(restored_story, restored_native)
        self.assertEqual(canonical_studio_project(restored_story, composed), saved)
        document = parse_document(composed)
        office = document.rooms[0]
        self.assertTrue(any(h.id == "Notebook" and h.pickup for h in office.hotspots))
        open_choice, hint_choice = office.talk_rules[0].choices
        self.assertEqual(open_choice.requires_inventory, ())
        self.assertEqual(hint_choice.requires_inventory, ("Notebook",))
        source = scummc_room_source(office)
        speaker = source.split("object Assistant {", 1)[1].split("    object ", 1)[0]
        guarded = source.split(f"object {hint_choice.object_id} {{", 1)[1].split("    object ", 1)[0]
        self.assertIn(f"setObjectState({open_choice.object_id},1);", speaker)
        self.assertIn(f"if(getObjectOwner(Notebook) == VAR_EGO) setObjectState({hint_choice.object_id},1);", speaker)
        self.assertNotIn(f"\n            setObjectState({hint_choice.object_id},1);", speaker)
        self.assertIn("state = 0;", guarded)
        self.assertIn("if(getObjectOwner(Notebook) != VAR_EGO) return;", guarded)
        self.assertIn("if(getObjectState(objA) != 1) return;", guarded)
        self.assertLess(guarded.index("if(getObjectOwner(Notebook) != VAR_EGO) return;"),
                        guarded.index("Die Notiz fuehrt ins Archiv."))
        self.assertNotIn("setObjectOwner(Notebook,0)", guarded)


if __name__ == "__main__":
    unittest.main()
