"""One authored pause is balanced around each native scene exit."""
from dataclasses import replace
import json
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture, scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import (
    ChangeRoomStep, DelayStep, GameDocument, InteractionSequence, TimedObjectStateStep,
    canonical_json, parse_document,
)
from adventure_studio.studio_sequences import sequence_scene_input_context, set_sequence_scene_input


class BalancedScenePause(unittest.TestCase):
    def setUp(self):
        self.room, self.target = scrolling_fixture(), destination_fixture()
        self.id = "Harbor|Key|Close"
        self.scene = InteractionSequence("Harbor", "Key", "Close",
                                         (DelayStep(4), ChangeRoomStep(self.target.name)))
        self.doc = GameDocument("HarborAdventure", (self.room, self.target),
                                interaction_sequences=(self.scene,))

    def test_flag_is_separate_and_stale_saved_variant_cannot_overwrite_it(self):
        initial = canonical_json(self.doc)
        context = sequence_scene_input_context(initial, self.id)
        changed = set_sequence_scene_input(initial, self.id, False, False, context,
                                           pause_background=True)
        scene, = parse_document(changed).interaction_sequences
        self.assertTrue(scene.pause_background)
        self.assertFalse(scene.block_input)
        self.assertFalse(scene.hide_cursor)
        self.assertEqual(changed, canonical_json(parse_document(changed)))
        with self.assertRaisesRegex(ValueError, "geladen"):
            set_sequence_scene_input(changed, self.id, False, False, context,
                                     pause_background=False)
        broken = json.loads(changed)
        broken["interaction_sequences"][0]["pause_background"] = 1
        with self.assertRaisesRegex(ValueError, "boolean"):
            parse_document(json.dumps(broken))

    def test_normal_and_skip_resume_before_room_exit_without_hiding_cursor(self):
        room = scummc_room_source(self.room)
        for skip in (False, True):
            with self.subTest(skip=skip):
                scene = replace(self.scene, pause_background=True, skippable=skip)
                source = inject_interaction_sequences(room, self.room.name, (scene,), (), (),
                                                      room_asset=self.room)
                begin, wait, end = "freezeUnfreeze(1);", "delaySeconds(4);", "freezeUnfreeze(0);"
                self.assertEqual((source.count(begin), source.count(end)), (1, 1))
                self.assertNotIn("softCursorOff();", source)
                self.assertLess(source.index("softUserPutOff();"), source.index(begin))
                self.assertLess(source.index(begin), source.index(wait))
                self.assertLess(source.index(wait), source.index(end))
                self.assertLess(source.index(end), source.index("softUserPutOn();"))
                self.assertLess(source.index("softUserPutOn();"),
                                source.index(f"startRoom({self.target.name});"))
                if skip:
                    self.assertLess(source.index("                }\n            }\n", source.index("try {")), source.index(end))
                    self.assertIn("cutscene(-1)", source)

    def test_already_running_single_timer_returns_after_paired_cleanup(self):
        scene = replace(self.scene, pause_background=True, steps=(TimedObjectStateStep("Door",4,2,1),))
        source = inject_interaction_sequences(scummc_room_source(self.room), self.room.name, (scene,), (), (),
                                              room_asset=self.room)
        self.assertRegex(source, r"if\(getObjectState\(Door\) == 2\) \{\n\s*freezeUnfreeze\(0\);\n"
                                 r"\s*softUserPutOn\(\);\n\s*return;")
        self.assertEqual(source.count("freezeUnfreeze(0);"),2)


if __name__ == "__main__":
    unittest.main()
