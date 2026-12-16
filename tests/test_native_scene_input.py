from dataclasses import replace
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_authored_scene_control_hooks, inject_interaction_sequences
from adventure_studio.scumm_project import (
    ChangeRoomStep, DelayStep, GameDocument, InteractionSequence, canonical_json,
    export_document, parse_document,
)
from adventure_studio import studio_sequences


class NativeSceneInputTest(unittest.TestCase):
    def setUp(self):
        self.target = destination_fixture()
        self.room = scrolling_fixture()
        self.scene = InteractionSequence("Harbor", "Key", "Close",
                                         (DelayStep(1), ChangeRoomStep(self.target.name)))
        self.other = replace(self.scene, verb="Open", steps=(DelayStep(2),))
        self.game = GameDocument("HarborAdventure", (self.room, self.target),
                                 interaction_sequences=(self.scene, self.other))

    def test_round_trip_independent_flags_without_changing_other_interaction(self):
        for block, hide in product((False, True), repeat=2):
            with self.subTest(block=block, hide=hide):
                original = canonical_json(self.game)
                loaded = studio_sequences.sequence_scene_input_context(original, "Harbor|Key|Close")
                raw = studio_sequences.set_sequence_scene_input(original, "Harbor|Key|Close", block, hide, loaded)
                saved = parse_document(raw)
                self.assertEqual(studio_sequences.sequence_scene_input_context(raw, "Harbor|Key|Close")[-2:],
                                 (block, hide))
                self.assertEqual(studio_sequences.sequence_scene_input_context(raw, "Harbor|Key|Open")[-2:],
                                 (False, False))
                self.assertEqual(saved.interaction_sequences[1], self.other)
                self.assertEqual(raw, canonical_json(saved))
                if not (block or hide):
                    self.assertEqual(raw, original)

    def test_save_rejects_stale_identity_and_non_boolean_flag(self):
        raw = canonical_json(self.game)
        loaded = studio_sequences.sequence_scene_input_context(raw, "Harbor|Key|Close")
        with self.assertRaisesRegex(ValueError, "geladen"):
            studio_sequences.set_sequence_scene_input(raw, "Harbor|Key|Open", True, False, loaded=loaded)
        changed = studio_sequences.set_sequence_scene_input(raw, "Harbor|Key|Close", True, False, loaded)
        with self.assertRaisesRegex(ValueError, "geladen"):
            studio_sequences.set_sequence_scene_input(changed, "Harbor|Key|Close", False, True, loaded=loaded)
        with self.assertRaisesRegex(ValueError, "boolean"):
            studio_sequences.set_sequence_scene_input(raw, "Harbor|Key|Close", "false", False, loaded)
        with self.assertRaisesRegex(ValueError, "boolean"):
            broken = json.loads(raw)
            broken["interaction_sequences"][0]["block_input"] = 1
            parse_document(json.dumps(broken))

    def test_paired_commands_encircle_actual_actions_and_end_before_transition(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            export_document(self.game, folder)
            room_source = (folder / "Harbor.scc").read_text()
        for skip, block, hide in product((False, True), repeat=3):
            with self.subTest(skip=skip, block=block, hide=hide):
                base = replace(self.scene, skippable=skip)
                scene = replace(base, block_input=block, hide_cursor=hide)
                source = inject_interaction_sequences(room_source, self.room.name, (scene,), (), (),
                                                      room_asset=self.room)
                for command, enabled in (("softUserPut", block), ("softCursor", hide)):
                    begin, end = command + "Off();", command + "On();"
                    self.assertEqual((source.count(begin), source.count(end)), (int(enabled), int(enabled)))
                    if enabled:
                        self.assertLess(source.index(begin), source.index("delaySeconds(1);"))
                        self.assertLess(source.index("delaySeconds(1);"), source.index(end))
                        self.assertLess(source.index(end), source.index(f"startRoom({self.target.name});"))
                        if skip:
                            self.assertLess(source.index(begin), source.index("cutscene(-1)"))
                            self.assertLess(source.index("                }\n            }\n", source.index("try {")), source.index(end))
                self.assertNotRegex(source, r"(?m)\b(?:userPut|cursor)(?:Off|On)\(\);")
                if not (block or hide):
                    self.assertEqual(source, inject_interaction_sequences(
                        room_source, self.room.name, (base,), (), (), room_asset=self.room))

    def test_only_opted_in_scenes_bypass_road_control_hooks(self):
        before = (
            "    script cutsceneStart(int type) {\n"
            "        hideCursor();\n"
            "    }\n"
            "    script cutsceneEnd(int type) {\n"
            "        showCursor();\n"
            "    }\n"
        )
        after = inject_authored_scene_control_hooks(before)
        bypass = "        if(type == -1) return;\n"
        self.assertEqual(after.count(bypass), 2)
        self.assertIn(bypass + "        hideCursor();", after)
        self.assertIn(bypass + "        showCursor();", after)
        self.assertEqual(after.replace(bypass, ""), before)
        with self.assertRaisesRegex(ValueError, "cutsceneEnd"):
            inject_authored_scene_control_hooks(before.replace("cutsceneEnd", "renamed"))
