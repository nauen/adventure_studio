"""Classic answer list authoring no longer needs separately rendered text pictures."""
import unittest
from dataclasses import replace

from adventure_studio.studio_dialogue_list import answer_lines, answer_height, direct_answer_ids
from adventure_studio.studio_project import parse_studio_project, canonical_studio_project
from adventure_studio.studio_sequences import compose_story_project
from adventure_studio.studio_service import change_dialogue_answer_list, change_dialogue_choice
from adventure_studio.scumm_project import parse_document
from examples.build_lighthouse_chapter import chapter_story
from adventure_studio.story_document import parse_story_document, canonical_story_json


class DialogueListTest(unittest.TestCase):
    def test_enable_edit_and_wrap_actual_story(self):
        story = parse_story_document(chapter_story())
        plain = canonical_story_json(replace(story, dialogues=tuple(replace(d, answer_list=False)
                                                                   for d in story.dialogues)))
        authored = change_dialogue_answer_list(plain, "FennaChart", True).story_json
        native = compose_story_project(authored)
        room = parse_document(native).rooms[0]
        ids = direct_answer_ids(room)
        self.assertEqual(len(ids), 3)
        rows = [h for h in room.hotspots if h.id in ids]
        self.assertTrue(all(len(set(h.sprite_pixels)) > 1 for h in rows))
        self.assertEqual(rows[1].y, rows[0].y + rows[0].height)
        text = "W" * 140
        self.assertGreater(len(answer_lines(text)), 2)
        self.assertGreater(answer_height(text), 24)
        choice = next(c for c in parse_story_document(authored).dialogue_choices if c.id == "AskFog")
        edit = change_dialogue_choice(authored, choice.id, text, choice.next_node_id,
                                      choice.requires_inventory).story_json
        revised = compose_story_project(edit, native)
        restored_story, restored = parse_studio_project(canonical_studio_project(edit, revised))
        self.assertEqual((restored_story, restored), (edit, revised))
        new = [h for h in parse_document(restored).rooms[0].hotspots if h.id in ids]
        self.assertEqual(new[0].height, answer_height(text))
        self.assertEqual(new[1].y, new[0].y + new[0].height)
        self.assertNotEqual(new[0].sprite_pixels, rows[0].sprite_pixels)
        edge = {new[0].sprite_pixels[y * new[0].width + new[0].width - 1]
                for y in range(new[0].height)}
        self.assertEqual(edge, {new[0].sprite_pixels[0]})


    def test_direct_rows_follow_wide_viewport_only(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_direct_dialogue_input
        story = parse_story_document(chapter_story())
        authored = change_dialogue_answer_list(canonical_story_json(story), "FennaChart", True).story_json
        from adventure_studio.story_to_scumm import compile_story_to_scumm
        room = compile_story_to_scumm(parse_story_document(authored), room_widths={story.starting_scene_id: 640}).rooms[0]
        self.assertGreater(room.geometry.room_width, room.geometry.viewport_width)
        ids = direct_answer_ids(room)
        rows = [h for h in room.hotspots if h.id in ids]
        source = scummc_room_source(room)
        for row in rows:
            self.assertIn(f"drawObjectAt({row.id},((VAR_CAMERA_POS_X", source)
        bootstrap = ('room ResRoom {\n'
                     '    script main (int bootParam) {\n'
                     '        int i,j;\n'
                     '        VAR_INVENTORY_SCRIPT = inventoryHandler;\n'
                     '    }\n'
                     '        // look who own the object\n        owner = getObjectOwner(objA);\n'
                     '                setCurrentVerb(SntcLine);\n                redrawVerb();\n'
                     '        selVerb = vrb;\n        setCurrentVerb(SntcLine);\n        redrawVerb();\n'
                     '        setCurrentVerb(SntcLine);\n        initVerb();\n        setVerbName("");\n}')
        injected = inject_direct_dialogue_input(bootstrap, (room,))
        self.assertIn("script ASDialogueScroll()", injected)
        self.assertIn("VAR_CAMERA_SCRIPT = ASDialogueScroll;", injected)
        self.assertLess(injected.index("int i,j;"), injected.index("VAR_CAMERA_SCRIPT = "))
        for row in rows:
            ref = f"{room.name}::{row.id}"
            self.assertIn(f"if(getObjectState({ref}) == 1 && getRoomObjectX({ref})", injected)
            self.assertIn(f"drawObjectAt({ref},((VAR_CAMERA_POS_X", injected)
        narrow = replace(room, geometry=replace(room.geometry, room_width=room.geometry.viewport_width))
        self.assertNotIn("VAR_CAMERA_SCRIPT", inject_direct_dialogue_input(bootstrap, (narrow,)))
