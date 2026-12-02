"""Evidence contract for the independent native Professor/Station jobs."""
import hashlib
import json
import tempfile
import unittest
from zipfile import ZipFile
from pathlib import Path
from unittest.mock import patch

from adventure_studio.reference_acceptance import record_linked_game, verify_reference


class ReferenceAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.game = self.root / "game"
        self.game.mkdir()
        for name in ("tentacle.000", "tentacle.001", "game-goal.json"):
            (self.game / name).write_bytes(name.encode("ascii"))
        self.evidence = self.root / "evidence"
        self.evidence.mkdir()
        record_linked_game(self.game, self.evidence)

    def report(self, name, **values):
        target = self.evidence / name / "dialogue-report.json"
        target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(values), encoding="utf-8")

    def professor(self):
        for name, order in (("archive-first", "archive-first"), ("witness-first", "witness-first")):
            self.report(name, passed=True, professor_hint_order=order,
                        native_both_endings_from_same_checkpoint=True,
                        loaded_witness_knowledge_restored=True,
                        loaded_archive_knowledge_restored=True)

    def station(self):
        target = self.evidence / "station-report.json"
        target.write_text(json.dumps({
            "passed": True, "native_checkpoint_unchanged": True,
            "native_loaded_alarm_inventory_power_cooling": True,
            "native_loaded_timeout_and_retry_succeeded": True,
            "native_evacuation_normal_and_escape_same_state": True,
            "native_both_paths_reached_ending_from_pre_window_checkpoint": True,
            "native_both_endings_same_visible_consequence": True,
        }), encoding="utf-8")

    def test_professor_requires_both_distinct_complete_orders(self):
        self.professor()
        result = verify_reference("professor", self.game, self.evidence)
        self.assertEqual(result["linked_sha256"]["tentacle.001"],
                         hashlib.sha256(b"tentacle.001").hexdigest())
        self.assertEqual(result["verified_replays"], ["archive-first", "witness-first"])
        self.report("witness-first", passed=True, professor_hint_order="archive-first",
                    native_both_endings_from_same_checkpoint=True,
                    loaded_witness_knowledge_restored=True,
                    loaded_archive_knowledge_restored=True)
        with self.assertRaises(ValueError):
            verify_reference("professor", self.game, self.evidence)
        self.professor()
        (self.evidence / "archive-first" / "dialogue-report.json").unlink()
        with self.assertRaises(ValueError):
            verify_reference("professor", self.game, self.evidence)

    def test_station_requires_checkpoint_and_both_endings(self):
        self.station()
        self.assertEqual(verify_reference("station", self.game, self.evidence)["verified_replays"],
                         ["station"])
        target = self.evidence / "station-report.json"
        report = json.loads(target.read_text())
        report["native_loaded_timeout_and_retry_succeeded"] = False
        target.write_text(json.dumps(report), encoding="utf-8")
        with self.assertRaises(ValueError):
            verify_reference("station", self.game, self.evidence)

    def test_rejects_resource_changes_and_missing_files(self):
        self.professor()
        (self.game / "tentacle.001").write_bytes(b"other resource")
        with self.assertRaises(ValueError):
            verify_reference("professor", self.game, self.evidence)
        (self.game / "tentacle.001").unlink()
        with self.assertRaises(ValueError):
            verify_reference("professor", self.game, self.evidence)

    @classmethod
    def setUpClass(cls):
        from examples.build_lighthouse import EXAMPLE, author_project
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import (
            author_exit_position, author_room_scale_curve, author_room_walkbox)

        with tempfile.TemporaryDirectory() as temporary:
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), Path(temporary))
        story, native = parse_studio_project(saved)
        from adventure_studio.studio_service import change_inventory_recipe
        from adventure_studio.studio_sequences import compose_story_project

        cls.original_recipe_story = story
        story = change_inventory_recipe(story, "RepairFuse", "Sicherung erfolgreich repariert.",
                                        "BrokenFuse", "Wire").story_json
        native = compose_story_project(story, native)
        native = author_exit_position(native, "Harbor", "Door", 240, 100,
                                      arrival_position=(104, 120))
        native = author_room_walkbox(native, "Workshop", 1,
                                     "40,80; 296,80; 296,145; 40,145")
        native = author_room_scale_curve(native, "LanternRoom", 1, 80, 70, 255, 150, "1")
        # Match the saved visual authoring changes in the Chrome workflow.
        from adventure_studio.studio_actors import move_actor
        from adventure_studio.studio_sequences import (
            append_sequence_step, append_selected_sequence_step,
            author_room_camera_plan, author_room_box_connections)

        native = move_actor(native, "SpeakerHarborMaster", "Harbor", 168, 130, "W")
        native = author_room_camera_plan(native, "Harbor", 68, 100, "set:160;follow_ego", True)
        native = append_sequence_step(native, "Harbor", "HarborNote", "Push",
            "Actor laufen lassen", "SpeakerHarborMaster", None, None, None, 144, 130)
        native = append_selected_sequence_step(native, "Harbor|HarborNote|Push",
            "Auf Actor warten", "SpeakerHarborMaster", None, None, None)
        native = append_sequence_step(native, "Harbor", "HarborNote", "Pull",
            "Actor-Raumtransfer mit Z-Clipping", "SpeakerHarborMaster", None, "MachineRoom", 1, 200, 120)
        native = append_sequence_step(native, "LanternRoom", "LightSwitch", "Pull",
            "Objekt versetzen", None, None, "LampCover", None, 208, 112)
        native = append_sequence_step(native, "Harbor", "HarborNote", "Close",
            "Kamera schwenken", None, None, None, None, 460, None)
        native = author_room_walkbox(native, "Harbor", 2, "616,80; 639,80; 639,145; 616,145")
        native = author_room_box_connections(native, "Harbor", "1-2")
        cls.lighthouse_saved = canonical_studio_project(story, native)
        cls.lighthouse_story, cls.lighthouse_native = parse_studio_project(cls.lighthouse_saved)

    def lighthouse(self, native=None, story=None):
        from adventure_studio.studio_project import canonical_studio_project

        from adventure_studio.studio_sequences import author_use_consumption

        native = self.lighthouse_native if native is None else native
        story = self.lighthouse_story if story is None else story
        saved = canonical_studio_project(story, native)
        kept = author_use_consumption(native, "Workshop", "DoorLocalRestorePower", False)
        (self.evidence / "fuse-kept.studio.json").write_text(
            canonical_studio_project(story, kept), encoding="utf-8")
        from adventure_studio.studio_sequences import set_sequence_condition, sequence_choices
        # Construct the intermediate state independently of the final guard.
        intermediate = native
        for room, target, verb, reference in (
                ("LanternRoom", "LightSwitch", "Push", "Workshop::DoorLocalRestorePower"),
                ("Harbor", "HarborMaster", "TalkTo", "LanternRoom::LampCover")):
            prefix = f"{room}|{target}|{verb}|"
            identity = next(value for _, value in sequence_choices(intermediate)
                            if value.startswith(prefix))
            intermediate = set_sequence_condition(intermediate, identity, reference, 1)
        (self.evidence / "light-guards-edited.studio.json").write_text(
            canonical_studio_project(story, intermediate), encoding="utf-8")
        mask = bytes(int(152 <= x <= 215 and 24 <= y <= 142)
                     for y in range(200) for x in range(320))
        (self.game / "project.json").write_text(native, encoding="utf-8")
        (self.game / "story.json").write_text(story, encoding="utf-8")
        (self.game / "README.txt").write_bytes(b"README.txt")
        for name in ("edited.studio.json", "reopened.studio.json"):
            (self.evidence / name).write_text(saved, encoding="utf-8")
        archive = self.evidence / "adventure.zip"
        with ZipFile(archive, "w") as bundle:
            for path in self.game.iterdir():
                bundle.write(path, path.name)
        browser = {
            "browser_run_context": json.loads((self.evidence / "run-context.json").read_text()),
            "passed": True, "edited_and_saved": True,
            "reopened_and_synced": True, "real_browser_native_export": True,
            "workshop_arrival_x": 104, "workshop_boundary_x": 40,
            "visual_arrival_edited_and_reopened": True,
            "workshop_visual_arrival": [104, 120],
            "walkbox_edited_and_reopened": True,
            "workshop_visual_corner_edits": [[1, 40, 80], [4, 40, 145]],
            "machine_visual_zplane_created_and_reopened": True,
            "machine_visual_zplane_sha256": hashlib.sha256(mask).hexdigest(),
            "actor_visual_placement": [168, 130],
            "actor_placement_edited_and_reopened": True,
            "harbor_visual_ego_start": [68, 100],
            "harbor_ego_start": [68, 100],
            "ego_start_edited_and_reopened": True,
            "visual_camera_cue_plan": "set:160;follow_ego",
            "visual_camera_cue_plan_reopened": True,
            "visual_camera_cue_plan_exported": True,
            "visual_box_links": "1-2",
            "visual_box_links_reopened": True,
            "visual_box_links_exported": True,
            "harbor_visual_walk_target": [144, 130],
            "harbor_visual_walk_exported": True,
            "visual_transfer": ["MachineRoom", 200, 120, 1],
            "visual_transfer_exported": True,
            "visual_object_move": ["LanternRoom", "LampCover", 208, 112],
            "visual_object_move_exported": True,
            "visual_camera_pan": 460,
            "visual_camera_pan_exported": True,
            "recipe_edited_and_synced": True,
            "recipe_edited_and_reopened": True,
            "power_consumption_edited_and_reopened": True,
            "light_guards_edited_and_reopened": True,
            "perspective_edited_and_reopened": True,
            "visual_scal_y2": 150,
            "visual_scal_exported": True,
            "native_zip_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            "linked_sha256": {name: hashlib.sha256((self.game / name).read_bytes()).hexdigest()
                              for name in ("tentacle.000", "tentacle.001")},
        }
        (self.evidence / "browser-report.json").write_text(json.dumps(browser))
        slot = self.evidence / "gameplay" / "lighthouse-saves-test" / "tentacle.s02"
        slot.parent.mkdir(parents=True, exist_ok=True)
        slot.write_bytes(b"synthetic checkpoint for verifier unit test")
        recipe_slot = slot.with_name("tentacle.s01")
        recipe_slot.parent.mkdir(parents=True, exist_ok=True)
        recipe_slot.write_bytes(b"synthetic pre-recipe checkpoint")
        linked = json.loads((self.evidence / "linked-before.json").read_text())
        context = json.loads((self.evidence / "run-context.json").read_text())
        self.report("gameplay", passed=True, native_game_ended=True,
                    native_linked_before_sha256=linked,
                    native_linked_after_sha256=linked,
                    native_run_context=context,
                    native_project_before_sha256=hashlib.sha256((self.game / "project.json").read_bytes()).hexdigest(),
                    native_project_after_sha256=hashlib.sha256((self.game / "project.json").read_bytes()).hexdigest(),
                    recipe_checkpoint_slot=str(recipe_slot.relative_to(self.evidence / "gameplay")),
                    recipe_checkpoint_sha256=hashlib.sha256(recipe_slot.read_bytes()).hexdigest(),
                    wrong_fuse_before_inventory=[0, 0, 0, 100, 80],
                    wrong_fuse_after_inventory=[0, 0, 0, 100, 80],
                    wrong_recipe_before_inventory=[64, 64, 0, 100, 80],
                    wrong_recipe_after_inventory=[64, 64, 0, 100, 80],
                    recipe_checkpoint_inventory=[64, 64, 0, 100, 80],
                    recipe_loaded_inventory=[64, 64, 0, 100, 80],
                    recipe_replays=[
                        {"order": ["BrokenFuse", "Wire"], "inventory": [0, 0, 64, 100, 80],
                         "result_slot_pixels": [0, 0, 64, 0, 0, 0, 0, 0]},
                        {"order": ["Wire", "BrokenFuse"], "inventory": [0, 0, 64, 100, 80],
                         "result_slot_pixels": [0, 0, 64, 0, 0, 0, 0, 0]}],
                    native_loaded_continued_to_end=True, native_save_created=True,
                    native_saved_room_power_inventory_restored=True,
                    power_before_inventory=[0, 0, 64, 100, 80],
                    power_before_workshop_pixels=[0, 0, 0, 100, 0],
                    power_restored_inventory=[0, 0, 0, 100, 80],
                    power_restored_workshop_pixels=[0, 0, 0, 0, 100],
                    power_persisted_inventory=[0, 0, 0, 100, 80],
                    power_persisted_workshop_pixels=[0, 0, 0, 0, 100],
                    native_saved_inventory=[0, 0, 0, 100, 80],
                    native_loaded_inventory=[0, 0, 0, 100, 80],
                    native_loaded_dialogue_inventory=[0, 0, 0, 100, 80],
                    native_prelight_inventory={
                        "original-caption": [0, 0, 64, 100, 80],
                        "original-dismissed": [0, 0, 64, 100, 80],
                        "loaded-caption": [0, 0, 0, 100, 80],
                    },
                    native_ending_inventory={
                        "uninterrupted-ready": [0, 0, 0, 100, 80],
                        "uninterrupted-caption": [0, 0, 0, 100, 80],
                        "loaded-ready": [0, 0, 0, 100, 80],
                        "loaded-caption": [0, 0, 0, 100, 80],
                    },
                    native_saved_workshop_pixels=[0, 0, 0, 0, 100],
                    native_loaded_workshop_pixels=[0, 0, 0, 0, 100],
                    native_lamp_blocked_ego_position=[224, 100.5],
                    native_lamp_state_pixels={
                        "lamp-before": [100, 0],
                        "lamp-blocked": [100, 0],
                        "lamp-before-switch": [100, 0],
                        "lamp-lit": [0, 100],
                        "lamp-persisted": [0, 100],
                        "loaded-lamp-unlit": [100, 0],
                        "loaded-lamp-lit": [0, 100],
                    },
                    npc_caption_ink_before=200, npc_caption_ink_after=100,
                    native_caption_comparisons={
                        "prelight_reload": [200, 200, 200],
                        "uninterrupted_ending": [200, 100, 50],
                        "loaded_ending": [200, 100, 50],
                        "ending_reload": [100, 100, 100],
                    },
                    native_loaded_prelight_caption_overlap=1.0,
                    native_ending_caption_overlap=1.0, native_ending_exit_code=0,
                    native_workshop_arrival_x=103.5, native_workshop_arrival_y=119.5,
                    native_workshop_boundary_x=40.0,
                    native_machine_foreground_pixels=[220, 0, 210],
                    native_lantern_perspective_pixels=[724, 1020, 1068, 730],
                    native_save_slot=str(slot.relative_to(self.evidence / "gameplay")),
                    native_save_sha256=hashlib.sha256(slot.read_bytes()).hexdigest(),
                    actor_pixels=1500, bound_actor_pixels_at_click=1500,
                    bound_actor_pixels_after_return=1400,
                    legacy_npc_pixels_before=0, legacy_click_reward_peak=0,
                    legacy_npc_pixels_after_return=0,
                    reward_start_scene_pixels=0, reward_start_inventory_pixels=0,
                    reward_pretalk_scene_pixels=0, reward_pretalk_inventory_pixels=0,
                    reward_scene_pixels=0, repeated_reward_scene_pixels=0,
                    reward_inventory_pixels=100, repeated_inventory_pixels=100,
                    repeated_reward_caption_ink=120, repeated_reward_dismissed_ink=0,
                    native_door_state_pixels={
                        "locked": [100, 0, 0, 0],
                        "note-picked": [100, 0, 100, 80],
                        "wrong-item": [100, 0, 100, 80],
                        "opened": [0, 100, 100, 80],
                    },
                    uninterrupted_native_ending_exit_code=0, loaded_native_ending_exit_code=0,
                    locked_before_reward=True,
                    wrong_item_preserved=True,
                    door_opened=True,
                    workshop_arrived=True,
                    returned_with_open_door_and_key=True,
                    wrong_recipe_preserved=True,
                    recipe_combined=True,
                    returned_with_repaired_fuse=True,
                    optional_note_preserved=True,
                    wrong_fuse_preserved=True,
                    fuse_consumed_power_restored=True,
                    power_state_persisted=True,
                    light_blocked_without_power=True,
                    light_enabled_with_power=True,
                    light_state_persisted=True,
                    different_npc_caption_after_light=True,
                    uninterrupted_native_game_ended=True,
                    loaded_open_door_restored=True,
                    loaded_light_rolled_back=True,
                    loaded_light_switch_usable=True,
                    free_passages_and_return=True,
                    prelight_dialogue_finished=True)

    def test_lighthouse_browser_report_must_match_current_ci_attempt(self):
        context = {"GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "42",
                   "GITHUB_RUN_ATTEMPT": "1", "GITHUB_JOB": "lighthouse",
                   "ADVENTURE_STUDIO_SCUMMC_REVISION": "b" * 40}
        with patch.dict("os.environ", context, clear=True):
            record_linked_game(self.game, self.evidence)
            self.lighthouse()
            verify_reference("lighthouse", self.game, self.evidence)
            target = self.evidence / "browser-report.json"
            report = json.loads(target.read_text())
            for value in (None, {}, [], {**context, "extra": "value"},
                          *({**context, key: "different"} for key in context)):
                with self.subTest(context=value):
                    broken = dict(report)
                    if value is None:
                        del broken["browser_run_context"]
                    else:
                        broken["browser_run_context"] = value
                    target.write_text(json.dumps(broken))
                    with self.assertRaisesRegex(ValueError, "browser_run_context"):
                        verify_reference("lighthouse", self.game, self.evidence)
            target.write_text(json.dumps(report))
            verify_reference("lighthouse", self.game, self.evidence)
            # Even fresh native measurements cannot validate an older
            # browser report when the export bytes are unchanged.
            with patch.dict("os.environ", {"GITHUB_RUN_ATTEMPT": "2"}):
                record_linked_game(self.game, self.evidence)
                gameplay = self.evidence / "gameplay" / "dialogue-report.json"
                native_report = json.loads(gameplay.read_text())
                native_report["native_run_context"] = {**context, "GITHUB_RUN_ATTEMPT": "2"}
                gameplay.write_text(json.dumps(native_report))
                with self.assertRaisesRegex(ValueError, "browser_run_context"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_gameplay_report_must_match_native_project_used_for_measurements(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        for field in ("native_project_before_sha256", "native_project_after_sha256"):
            for value in (None, "", [], "0" * 64):
                with self.subTest(field=field, value=value):
                    broken = dict(report)
                    if value is None:
                        del broken[field]
                    else:
                        broken[field] = value
                    target.write_text(json.dumps(broken))
                    with self.assertRaisesRegex(ValueError, field):
                        verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps({**report, "native_project_before_sha256": "0" * 64,
                                      "native_project_after_sha256": "0" * 64}))
        with self.assertRaisesRegex(ValueError, "native_project_before_sha256"):
            verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_gameplay_report_must_match_linked_build_and_ci_attempt(self):
        context = {"GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "42",
                   "GITHUB_RUN_ATTEMPT": "1", "GITHUB_JOB": "reference-native",
                   "ADVENTURE_STUDIO_SCUMMC_REVISION": "b" * 40}
        with patch.dict("os.environ", context, clear=True):
            record_linked_game(self.game, self.evidence)
            self.lighthouse()
            verify_reference("lighthouse", self.game, self.evidence)
            target = self.evidence / "gameplay" / "dialogue-report.json"
            report = json.loads(target.read_text())
            for field in ("native_linked_before_sha256", "native_linked_after_sha256",
                          "native_run_context"):
                for value in (None, {}, []):
                    with self.subTest(field=field, value=value):
                        broken = dict(report)
                        if value is None:
                            del broken[field]
                        else:
                            broken[field] = value
                        target.write_text(json.dumps(broken))
                        with self.assertRaisesRegex(ValueError, field):
                            verify_reference("lighthouse", self.game, self.evidence)
            for field in ("native_linked_before_sha256", "native_linked_after_sha256"):
                for name in report[field]:
                    with self.subTest(field=field, name=name):
                        changed = {**report[field], name: "0" * 64}
                        target.write_text(json.dumps({**report, field: changed}))
                        with self.assertRaisesRegex(ValueError, field):
                            verify_reference("lighthouse", self.game, self.evidence)
            for key in context:
                with self.subTest(key=key):
                    changed = {**context, key: "different"}
                    target.write_text(json.dumps({**report, "native_run_context": changed}))
                    with self.assertRaisesRegex(ValueError, "native_run_context"):
                        verify_reference("lighthouse", self.game, self.evidence)
            target.write_text(json.dumps(report))
            verify_reference("lighthouse", self.game, self.evidence)
            # Keep the outer record and browser current so only the stale
            # gameplay identity can cause this rejection.
            with patch.dict("os.environ", {"GITHUB_RUN_ATTEMPT": "2"}):
                record_linked_game(self.game, self.evidence)
                browser = self.evidence / "browser-report.json"
                browser_report = json.loads(browser.read_text())
                browser_report["browser_run_context"] = {**context, "GITHUB_RUN_ATTEMPT": "2"}
                browser.write_text(json.dumps(browser_report))
                with self.assertRaisesRegex(ValueError, "native_run_context"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_exact_downloaded_zip_and_complete_browser_report(self):
        self.lighthouse()
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertEqual(result["verified_replays"], ["gameplay"])
        report_path = self.evidence / "browser-report.json"
        report = json.loads(report_path.read_text())
        report["linked_sha256"] = {}
        report_path.write_text(json.dumps(report))
        with self.assertRaises(ValueError):
            verify_reference("lighthouse", self.game, self.evidence)
        self.lighthouse()
        (self.game / "project.json").write_bytes(b"not the exported project")
        with self.assertRaises(ValueError):
            verify_reference("lighthouse", self.game, self.evidence)
        self.lighthouse()
        (self.evidence / "reopened.studio.json").write_bytes(b"different project")
        with self.assertRaises(ValueError):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_saved_project_to_match_both_exported_documents(self):
        from adventure_studio.studio_project import canonical_studio_project
        from adventure_studio.studio_sequences import author_exit_position

        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        other_native = author_exit_position(self.lighthouse_native, "Harbor", "Door", 240, 100,
                                            arrival_position=(105, 120))
        other_story = json.loads(self.lighthouse_story)
        other_story["story"]["chapters"][0]["title"] = "Different saved story"
        for saved in (
            "not a Studio document",
            canonical_studio_project(self.lighthouse_story, other_native),
            canonical_studio_project(json.dumps(other_story), self.lighthouse_native),
        ):
            with self.subTest(case=saved[:50]):
                for name in ("edited.studio.json", "reopened.studio.json"):
                    (self.evidence / name).write_text(saved, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Lighthouse saved Studio project"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_browser_perspective_edit_and_reopen(self):
        self.lighthouse()
        target = self.evidence / "browser-report.json"
        report = json.loads(target.read_text())
        del report["perspective_edited_and_reopened"]
        target.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "perspective_edited_and_reopened"):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_visual_perspective_matching_export(self):
        from adventure_studio.studio_sequences import author_room_scale_curve

        self.lighthouse()
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertEqual(result["visual_scal_y2"], 150)
        target = self.evidence / "browser-report.json"
        report = json.loads(target.read_text())
        for field, value in (("visual_scal_y2", None), ("visual_scal_y2", 155),
                             ("visual_scal_y2", 150.0), ("visual_scal_exported", False)):
            with self.subTest(field=field, value=value):
                target.write_text(json.dumps({**report, field: value}))
                with self.assertRaisesRegex(ValueError, "perspective"):
                    verify_reference("lighthouse", self.game, self.evidence)

        # The ZIP and both Studio files agree, but the original curve or
        # a different walkbox binding must not pass as the browser edit.
        from adventure_studio.scumm_project import canonical_json, parse_document

        old_curve = author_room_scale_curve(self.lighthouse_native, "LanternRoom",
                                             1, 80, 70, 255, 155, "1")
        unbound = json.loads(self.lighthouse_native)
        lantern = next(room for room in unbound["rooms"] if room["name"] == "LanternRoom")
        del lantern["walkboxes"][0]["scale_slot"]
        unbound_native = canonical_json(parse_document(json.dumps(unbound)))
        for native in (old_curve, unbound_native):
            with self.subTest(case="old curve" if native == old_curve else "unbound walkbox"):
                self.lighthouse(native)
                with self.assertRaisesRegex(ValueError, "perspective"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_visual_arrival_matching_export(self):
        self.lighthouse()
        target = self.evidence / "browser-report.json"
        report = json.loads(target.read_text())
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertEqual(result["workshop_visual_arrival"], [104, 120])
        self.assertEqual(result["workshop_arrival_y"], 120)
        self.assertEqual(result["native_workshop_arrival_y"], 119.5)
        for field, value in (("visual_arrival_edited_and_reopened", False),
                             ("workshop_visual_arrival", None),
                             ("workshop_visual_arrival", [104, 100]),
                             ("workshop_visual_arrival", [104.0, 120]),
                             ("workshop_arrival_x", 103)):
            with self.subTest(field=field, value=value):
                target.write_text(json.dumps({**report, field: value}))
                with self.assertRaises(ValueError):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_native_arrival_at_the_browser_edited_position(self):
        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for observed in (None, 60, True, 115):
            with self.subTest(observed=observed):
                target.write_text(json.dumps({**report, "native_workshop_arrival_x": observed}))
                with self.assertRaisesRegex(ValueError, "arrival"):
                    verify_reference("lighthouse", self.game, self.evidence)
        report.pop("native_workshop_arrival_x")
        target.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "arrival"):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_observed_switch_approach_for_negative_light_gate(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        field = "native_lamp_blocked_ego_position"
        for value in (None, [], [172.5, 100.5], [224, 120],
                      [True, 100], [224, float("nan")], [224, 100, 0]):
            with self.subTest(position=value):
                broken = dict(report)
                if value is None:
                    del broken[field]
                else:
                    broken[field] = value
                target.write_text(json.dumps(broken))
                with self.assertRaisesRegex(ValueError, "switch approach"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_native_arrival_y_not_just_x(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for observed in (None, 100, True, 129, float("nan")):
            with self.subTest(observed=observed):
                target.write_text(json.dumps({**report, "native_workshop_arrival_y": observed}))
                with self.assertRaisesRegex(ValueError, "arrival"):
                    verify_reference("lighthouse", self.game, self.evidence)
        report.pop("native_workshop_arrival_y")
        target.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "arrival"):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_browser_walkbox_edit(self):
        self.lighthouse()
        target = self.evidence / "browser-report.json"
        report = json.loads(target.read_text())
        del report["walkbox_edited_and_reopened"]
        target.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "walkbox_edited_and_reopened"):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_visual_walkbox_edits_matching_export(self):
        self.lighthouse()
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertEqual(result["workshop_visual_corner_edits"], [[1, 40, 80], [4, 40, 145]])
        target = self.evidence / "browser-report.json"
        report = json.loads(target.read_text())
        for edits in (None, [], [[1, 40, 80]], [[1, 40, 80], [1, 40, 145]],
                      [[1, 39, 80], [4, 40, 145]], [[1, 24, 80], [4, 24, 145]],
                      [[True, 40, 80], [4, 40, 145]]):
            with self.subTest(edits=edits):
                target.write_text(json.dumps({**report, "workshop_visual_corner_edits": edits}))
                with self.assertRaisesRegex(ValueError, "visual walkbox"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps({**report, "workshop_boundary_x": 41}))
        with self.assertRaisesRegex(ValueError, "visual walkbox"):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_native_walkbox_boundary(self):
        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for observed in (None, 2, 24, 60, True):
            with self.subTest(observed=observed):
                target.write_text(json.dumps({**report, "native_workshop_boundary_x": observed}))
                with self.assertRaisesRegex(ValueError, "boundary"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_created_visual_mask_matching_native_export(self):
        self.lighthouse()
        target = self.evidence / "browser-report.json"
        report = json.loads(target.read_text())
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertEqual(result["machine_visual_zplane_sha256"],
                         report["machine_visual_zplane_sha256"])
        for field, value in (("machine_visual_zplane_created_and_reopened", False),
                             ("machine_visual_zplane_sha256", None),
                             ("machine_visual_zplane_sha256", "0" * 64)):
            with self.subTest(field=field, value=value):
                target.write_text(json.dumps({**report, field: value}))
                with self.assertRaises(ValueError):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_visible_hidden_visible_foreground(self):
        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for counts in (None, [220, 180, 210], [0, 0, 210], [220, 0, 0],
                       [220, -1, 210], [220, False, 210], [220, 0]):
            with self.subTest(counts=counts):
                target.write_text(json.dumps({**report, "native_machine_foreground_pixels": counts}))
                with self.assertRaisesRegex(ValueError, "foreground"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_native_perspective_growth_and_return(self):
        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for counts in (None, [724, 1020, 1068], [724, 724, 724, 724],
                       [724, 1020, 1068, 1068], [724, 1020, 1068, 0],
                       [724, 1020, 1068, True], [0, 1020, 1068, 724]):
            with self.subTest(counts=counts):
                target.write_text(json.dumps({**report, "native_lantern_perspective_pixels": counts}))
                with self.assertRaisesRegex(ValueError, "perspective"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_rejects_missing_individual_gameplay_evidence(self):
        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for field in ("locked_before_reward",
                      "wrong_item_preserved",
                      "door_opened",
                      "workshop_arrived",
                      "returned_with_open_door_and_key",
                      "wrong_recipe_preserved",
                      "recipe_combined",
                      "returned_with_repaired_fuse",
                      "optional_note_preserved",
                      "wrong_fuse_preserved",
                      "fuse_consumed_power_restored",
                      "power_state_persisted",
                      "light_blocked_without_power",
                      "light_enabled_with_power",
                      "light_state_persisted",
                      "different_npc_caption_after_light",
                      "uninterrupted_native_game_ended",
                      "loaded_open_door_restored",
                      "loaded_light_rolled_back",
                      "loaded_light_switch_usable",
                      "free_passages_and_return",
                      "prelight_dialogue_finished"):
            with self.subTest(field=field):
                incomplete = dict(report)
                del incomplete[field]
                target.write_text(json.dumps(incomplete))
                with self.assertRaisesRegex(ValueError, field):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_both_browser_edited_light_guards(self):
        from adventure_studio.studio_sequences import set_sequence_condition

        self.lighthouse()
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertTrue(result["light_guards_verified"])
        browser_path = self.evidence / "browser-report.json"
        report = json.loads(browser_path.read_text())
        browser_path.write_text(json.dumps({**report, "light_guards_edited_and_reopened": False}))
        with self.assertRaisesRegex(ValueError, "light_guards"):
            verify_reference("lighthouse", self.game, self.evidence)
        self.lighthouse()
        (self.evidence / "light-guards-edited.studio.json").write_bytes(
            (self.evidence / "edited.studio.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "light guard"):
            verify_reference("lighthouse", self.game, self.evidence)
        for identity, reference in (
                ("LanternRoom|LightSwitch|Push|Workshop::DoorLocalRestorePower|2",
                 "Workshop::DoorLocalRestorePower"),
                ("Harbor|HarborMaster|TalkTo|LanternRoom::LampCover|0", "LanternRoom::LampCover")):
            with self.subTest(identity=identity):
                self.lighthouse(set_sequence_condition(self.lighthouse_native, identity, reference, 1))
                with self.assertRaisesRegex(ValueError, "light guard"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_browser_consumption_edit_and_exported_rule(self):
        from adventure_studio.studio_sequences import author_use_consumption

        self.lighthouse()
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertTrue(result["power_consumes_repaired_fuse"])
        browser_path = self.evidence / "browser-report.json"
        report = json.loads(browser_path.read_text())
        browser_path.write_text(json.dumps({**report, "power_consumption_edited_and_reopened": False}))
        with self.assertRaisesRegex(ValueError, "power_consumption"):
            verify_reference("lighthouse", self.game, self.evidence)
        self.lighthouse()
        kept = self.evidence / "fuse-kept.studio.json"
        kept.write_bytes((self.evidence / "edited.studio.json").read_bytes())
        with self.assertRaisesRegex(ValueError, "consumption"):
            verify_reference("lighthouse", self.game, self.evidence)
        self.lighthouse(author_use_consumption(
            self.lighthouse_native, "Workshop", "DoorLocalRestorePower", False))
        with self.assertRaisesRegex(ValueError, "consumption"):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_visual_authoring_reports_and_matching_export(self):
        from adventure_studio.studio_actors import move_actor
        from adventure_studio.studio_sequences import author_room_camera_plan

        self.lighthouse()
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertTrue(result["visual_authoring_export_verified"])
        target = self.evidence / "browser-report.json"
        report = json.loads(target.read_text())
        for field in ("actor_placement_edited_and_reopened", "ego_start_edited_and_reopened",
                      "visual_camera_cue_plan_reopened", "visual_camera_cue_plan_exported",
                      "visual_box_links_reopened", "visual_box_links_exported",
                      "harbor_visual_walk_exported", "visual_transfer_exported",
                      "visual_object_move_exported", "visual_camera_pan_exported"):
            with self.subTest(field=field):
                target.write_text(json.dumps({**report, field: False}))
                with self.assertRaisesRegex(ValueError, field):
                    verify_reference("lighthouse", self.game, self.evidence)
        for field, value in (("actor_visual_placement", [160, 130]),
                             ("harbor_visual_ego_start", [60, 100]),
                             ("harbor_ego_start", [68, 101]),
                             ("visual_camera_cue_plan", "follow_ego"),
                             ("visual_box_links", ""),
                             ("harbor_visual_walk_target", [144, 129]),
                             ("visual_transfer", ["MachineRoom", 200, 120, True]),
                             ("visual_object_move", ["LanternRoom", "LampCover", 200, 112]),
                             ("visual_camera_pan", 460.0)):
            with self.subTest(field=field):
                target.write_text(json.dumps({**report, field: value}))
                with self.assertRaisesRegex(ValueError, field):
                    verify_reference("lighthouse", self.game, self.evidence)
        for native in (move_actor(self.lighthouse_native, "SpeakerHarborMaster", "Harbor", 160, 130, "W"),
                       author_room_camera_plan(self.lighthouse_native, "Harbor", 60, 100,
                                               "set:160;follow_ego", True)):
            self.lighthouse(native)
            with self.assertRaisesRegex(ValueError, "visual authoring"):
                verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_browser_edited_recipe_in_both_exported_documents(self):
        from adventure_studio.scumm_project import canonical_json, parse_document
        from adventure_studio.scumm_assets import CombineRule
        from dataclasses import replace

        self.lighthouse()
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertTrue(result["recipe_edit_verified"])
        browser_path = self.evidence / "browser-report.json"
        report = json.loads(browser_path.read_text())
        for field in ("recipe_edited_and_synced", "recipe_edited_and_reopened"):
            with self.subTest(field=field):
                browser_path.write_text(json.dumps({**report, field: False}))
                with self.assertRaisesRegex(ValueError, field):
                    verify_reference("lighthouse", self.game, self.evidence)
        # The old Story and its recomposed native document agree with one
        # another, but do not describe the required browser edit.
        from adventure_studio.studio_sequences import compose_story_project

        old_native = compose_story_project(self.original_recipe_story, self.lighthouse_native)
        self.lighthouse(old_native, story=self.original_recipe_story)
        gameplay_path = self.evidence / "gameplay" / "dialogue-report.json"
        gameplay = json.loads(gameplay_path.read_text())
        gameplay["recipe_replays"].reverse()
        gameplay_path.write_text(json.dumps(gameplay))
        with self.assertRaisesRegex(ValueError, "recipe differs from the browser-edited Story"):
            verify_reference("lighthouse", self.game, self.evidence)

        project = parse_document(self.lighthouse_native)
        workshop = next(room for room in project.rooms if room.name == "Workshop")
        for rule in (CombineRule("Wire", "BrokenFuse", "RepairedFuse", "Sicherung erfolgreich repariert."),
                     CombineRule("BrokenFuse", "Wire", "RepairedFuse", "Die Sicherung ist repariert.")):
            with self.subTest(rule=rule):
                changed = replace(project, rooms=tuple(
                    replace(room, combine_rules=(rule,)) if room == workshop else room
                    for room in project.rooms))
                # Saving a combined Studio file regenerates its recipe from
                # Story. An independently changed native export therefore
                # fails the earlier saved-project/ZIP equality contract.
                self.lighthouse(canonical_json(changed))
                with self.assertRaisesRegex(ValueError, "saved Studio project"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_negative_inventory_controls_require_unchanged_complete_inventory(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        for action in ("wrong_fuse", "wrong_recipe"):
            for phase in ("before", "after"):
                field = f"{action}_{phase}_inventory"
                original = report[field]
                invalid = (None, [], [True, *original[1:]], [-1, *original[1:]],
                           [float(original[0]), *original[1:]],
                           [*original[:3], 0, original[4]],
                           [*original[:4], 0],
                           [*original[:2], 64, *original[3:]],
                           [64 if action == "wrong_fuse" else 0, *original[1:]],
                           [original[0], 64 if action == "wrong_fuse" else 0, *original[2:]])
                for value in invalid:
                    with self.subTest(field=field, value=value):
                        broken = dict(report)
                        if value is None:
                            del broken[field]
                        else:
                            broken[field] = value
                        target.write_text(json.dumps(broken))
                        with self.assertRaisesRegex(ValueError, action):
                            verify_reference("lighthouse", self.game, self.evidence)
        # Even two identical corrupted negative-control snapshots cannot
        # bypass the independently established checkpoint inventory.
        for action, counts in (("wrong_fuse", [64, 0, 0, 100, 80]),
                               ("wrong_recipe", [80, 64, 0, 100, 80])):
            with self.subTest(action=action):
                broken = {**report, f"{action}_before_inventory": counts,
                          f"{action}_after_inventory": counts}
                target.write_text(json.dumps(broken))
                with self.assertRaisesRegex(ValueError, action):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_both_recipe_orders_from_restored_checkpoint(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertEqual(result["native_recipe_orders"],
                         [["BrokenFuse", "Wire"], ["Wire", "BrokenFuse"]])
        first, second = report["recipe_replays"]
        for field, value in (
                ("recipe_replays", [first]),
                ("recipe_replays", [first, first]),
                ("recipe_replays", [first, {**second, "inventory": [64, 0, 64, 100, 80]}]),
                ("recipe_replays", [first, {**second, "inventory": [0, 0, 128, 100, 80]}]),
                ("recipe_replays", [first, {**second, "inventory": [0, 0, 64, 100, 40]}]),
                ("recipe_checkpoint_inventory", [64, 64, 64, 100, 80]),
                ("recipe_loaded_inventory", [0, 64, 0, 100, 80]),
                ("recipe_checkpoint_sha256", None)):
            with self.subTest(field=field, value=value):
                target.write_text(json.dumps({**report, field: value}))
                with self.assertRaisesRegex(ValueError, "recipe"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        slot = target.parent / report["recipe_checkpoint_slot"]
        slot.write_bytes(b"changed checkpoint")
        with self.assertRaisesRegex(ValueError, "recipe"):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_one_result_icon_in_each_recipe_replay(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        for index in range(2):
            for invalid in (None, [], [0] * 8, [32, 32, 0, 0, 0, 0, 0, 0],
                            [64, 64, 0, 0, 0, 0, 0, 0],
                            [54, 10, 0, 0, 0, 0, 0, 0],
                            [64, False, 0, 0, 0, 0, 0, 0],
                            [64, -1, 0, 0, 0, 0, 0, 0],
                            [65, 0, 0, 0, 0, 0, 0, 0]):
                with self.subTest(replay=index, slots=invalid):
                    replays = [dict(replay) for replay in report["recipe_replays"]]
                    if invalid is None:
                        del replays[index]["result_slot_pixels"]
                    else:
                        replays[index]["result_slot_pixels"] = invalid
                    target.write_text(json.dumps({**report, "recipe_replays": replays}))
                    with self.assertRaisesRegex(ValueError, "recipe"):
                        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_distinct_native_checkpoints_in_same_save_directory(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertEqual(result["native_recipe_checkpoint_slot"], report["recipe_checkpoint_slot"])
        self.assertEqual(result["native_save_slot"], report["native_save_slot"])
        for invalid in (None, report["native_save_slot"], "../tentacle.s01",
                        "lighthouse-saves-other/tentacle.s01",
                        "lighthouse-saves-test/tentacle.s00"):
            with self.subTest(slot=invalid):
                target.write_text(json.dumps({**report, "recipe_checkpoint_slot": invalid}))
                with self.assertRaisesRegex(ValueError, "recipe|save"):
                    verify_reference("lighthouse", self.game, self.evidence)
        # Native slot allocation is not part of the authored puzzle contract.
        old = target.parent / report["native_save_slot"]
        alternate = old.with_name("tentacle.s07")
        old.rename(alternate)
        report["native_save_slot"] = str(alternate.relative_to(target.parent))
        target.write_text(json.dumps(report))
        self.assertEqual(verify_reference("lighthouse", self.game, self.evidence)["native_save_slot"],
                         report["native_save_slot"])

    def test_lighthouse_requires_measured_power_transition_and_room_return(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        for phase in ("before", "restored", "persisted"):
            for kind in ("inventory", "workshop_pixels"):
                field = f"power_{phase}_{kind}"
                original = report[field]
                invalid = [None, [], [True, *original[1:]], [-1, *original[1:]],
                           [10, *original[1:]], [0.0, *original[1:]]]
                if kind == "inventory":
                    invalid.extend(([0, 0, original[2], 0, 80],
                                    [0, 0, original[2], 100, 0],
                                    [0, 0, 0 if phase == "before" else 64, 100, 80]))
                else:
                    invalid.extend(([0, 0, 10, *original[3:]],
                                    [0, 0, 0, 0, 0],
                                    [0, 0, 0, 100, 100],
                                    [0, 0, 0, original[4], original[3]]))
                for value in invalid:
                    with self.subTest(field=field, value=value):
                        broken = dict(report)
                        if value is None:
                            del broken[field]
                        else:
                            broken[field] = value
                        target.write_text(json.dumps(broken))
                        with self.assertRaisesRegex(ValueError, field):
                            verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_measured_lamp_states_including_reload(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        states = report["native_lamp_state_pixels"]
        for frame, expected in states.items():
            present = 0 if expected[0] else 1
            absent = 1 - present
            too_few = list(expected)
            too_few[present] = 39
            mixed = list(expected)
            mixed[absent] = 10
            for value in (None, [], list(reversed(expected)), [0, 0],
                          too_few, mixed, [True, 100], [100, False],
                          [-1, 100], [100.0, 0], [100, 0, 0]):
                with self.subTest(frame=frame, value=value):
                    broken = dict(states)
                    if value is None:
                        del broken[frame]
                    else:
                        broken[frame] = value
                    target.write_text(json.dumps({**report, "native_lamp_state_pixels": broken}))
                    with self.assertRaisesRegex(ValueError, "lamp"):
                        verify_reference("lighthouse", self.game, self.evidence)
        for value in (None, [], {}, {**states, "unexpected-frame": [100, 0]}):
            with self.subTest(states=value):
                target.write_text(json.dumps({**report, "native_lamp_state_pixels": value}))
                with self.assertRaisesRegex(ValueError, "lamp"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_stage_correct_inventory_during_prelight_dialogues(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        states = report["native_prelight_inventory"]
        for phase, counts in states.items():
            incorrect_result = 0 if phase.startswith("original-") else 64
            for value in (None, [], [True, *counts[1:]], [-1, *counts[1:]],
                          [0.0, *counts[1:]], [10, *counts[1:]],
                          [0, 10, *counts[2:]],
                          [0, 0, incorrect_result, *counts[3:]],
                          [*counts[:3], 0, counts[4]], [*counts[:4], 0]):
                with self.subTest(phase=phase, value=value):
                    broken = dict(states)
                    if value is None:
                        del broken[phase]
                    else:
                        broken[phase] = value
                    target.write_text(json.dumps({**report, "native_prelight_inventory": broken}))
                    with self.assertRaisesRegex(ValueError, "prelight inventory"):
                        verify_reference("lighthouse", self.game, self.evidence)
        for value in (None, [], {}, {**states, "unexpected": [0, 0, 0, 100, 80]}):
            with self.subTest(states=value):
                target.write_text(json.dumps({**report, "native_prelight_inventory": value}))
                with self.assertRaisesRegex(ValueError, "prelight inventory"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_complete_inventory_during_both_success_dialogues(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        states = report["native_ending_inventory"]
        for phase in states:
            for value in (None, [], [True, 0, 0, 100, 80],
                          [-1, 0, 0, 100, 80], [0.0, 0, 0, 100, 80],
                          [10, 0, 0, 100, 80], [0, 10, 0, 100, 80],
                          [0, 0, 10, 100, 80], [0, 0, 0, 101, 80],
                          [0, 0, 0, 100, 0]):
                with self.subTest(phase=phase, value=value):
                    broken = dict(states)
                    if value is None:
                        del broken[phase]
                    else:
                        broken[phase] = value
                    target.write_text(json.dumps({**report, "native_ending_inventory": broken}))
                    with self.assertRaisesRegex(ValueError, "ending inventory"):
                        verify_reference("lighthouse", self.game, self.evidence)
        for value in (None, [], {}, {**states, "unexpected": [0, 0, 0, 100, 80]}):
            with self.subTest(states=value):
                target.write_text(json.dumps({**report, "native_ending_inventory": value}))
                with self.assertRaisesRegex(ValueError, "ending inventory"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_consistent_native_caption_comparisons(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        comparisons = report["native_caption_comparisons"]
        for phase in comparisons:
            for value in (None, [], [True, 100, 50], [200, 100.0, 50],
                          [200, 100, -1], [200, 100, 101], [0, 0, 0]):
                with self.subTest(phase=phase, value=value):
                    broken = dict(comparisons)
                    if value is None:
                        del broken[phase]
                    else:
                        broken[phase] = value
                    target.write_text(json.dumps({**report, "native_caption_comparisons": broken}))
                    with self.assertRaisesRegex(ValueError, "caption"):
                        verify_reference("lighthouse", self.game, self.evidence)
        for phase, value in (
                ("prelight_reload", [200, 200, 180]),
                ("uninterrupted_ending", [200, 170, 100]),
                ("loaded_ending", [200, 200, 200]),
                ("loaded_ending", [200, 30, 20]),
                ("loaded_ending", [199, 100, 50]),
                ("ending_reload", [100, 99, 99]),
                ("ending_reload", [100, 100, 95])):
            with self.subTest(phase=phase, value=value):
                broken = {**comparisons, phase: value}
                target.write_text(json.dumps({**report, "native_caption_comparisons": broken}))
                with self.assertRaisesRegex(ValueError, "caption"):
                    verify_reference("lighthouse", self.game, self.evidence)
        for field, value in (("npc_caption_ink_before", 201), ("npc_caption_ink_after", True),
                             ("native_ending_caption_overlap", 0.9),
                             ("native_loaded_prelight_caption_overlap", 0.9)):
            with self.subTest(field=field):
                target.write_text(json.dumps({**report, field: value}))
                with self.assertRaisesRegex(ValueError, "caption"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_measured_restored_state_and_prelight_dialogue(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        result = verify_reference("lighthouse", self.game, self.evidence)
        self.assertEqual(result["native_loaded_inventory"], [0, 0, 0, 100, 80])
        self.assertEqual(result["native_loaded_prelight_caption_overlap"], 1.0)
        for field, value in (
                ("native_saved_inventory", None),
                ("native_saved_inventory", [0, 0, 0, 100, 40]),
                ("native_loaded_inventory", [64, 0, 0, 100, 80]),
                ("native_loaded_inventory", [False, 0, 0, 100, 80]),
                ("native_loaded_dialogue_inventory", [0, 0, 0, 200, 80]),
                ("native_loaded_dialogue_inventory", [0, 0, 0, 100, 0]),
                ("native_saved_workshop_pixels", [0, 0, 64, 0, 100]),
                ("native_loaded_workshop_pixels", [64, 0, 0, 0, 100]),
                ("native_loaded_workshop_pixels", [0, 0, 0, 100, 0]),
                ("native_loaded_prelight_caption_overlap", 0.84),
                ("native_loaded_prelight_caption_overlap", True)):
            with self.subTest(field=field, value=value):
                target.write_text(json.dumps({**report, field: value}))
                with self.assertRaisesRegex(ValueError, "LH05"):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_unchanged_retained_native_save(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        slot = target.parent / report["native_save_slot"]
        verify_reference("lighthouse", self.game, self.evidence)
        for name in (None, "../tentacle.s01", "lighthouse-saves-test/other.s01",
                     "lighthouse-saves-test/tentacle.s00", report["recipe_checkpoint_slot"]):
            with self.subTest(slot=name):
                target.write_text(json.dumps({**report, "native_save_slot": name}))
                with self.assertRaisesRegex(ValueError, "save"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        slot.write_bytes(b"changed checkpoint")
        with self.assertRaisesRegex(ValueError, "save"):
            verify_reference("lighthouse", self.game, self.evidence)
        slot.unlink()
        with self.assertRaisesRegex(ValueError, "save"):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_native_bound_npc_measurements(self):
        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for field, invalid in (
                ("actor_pixels", 1199),
                ("bound_actor_pixels_at_click", 1199),
                ("bound_actor_pixels_after_return", 1199),
                ("legacy_npc_pixels_before", 10),
                ("legacy_click_reward_peak", 10),
                ("legacy_npc_pixels_after_return", 10)):
            for value in (None, invalid, -1, True, 1200.0):
                with self.subTest(field=field, value=value):
                    broken = dict(report)
                    if value is None:
                        del broken[field]
                    else:
                        broken[field] = value
                    target.write_text(json.dumps(broken))
                    with self.assertRaisesRegex(ValueError, field):
                        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_measured_door_transition_and_retained_items(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        states = report["native_door_state_pixels"]
        for frame, expected in states.items():
            present = 1 if frame == "opened" else 0
            absent = 1 - present
            too_few = list(expected)
            too_few[present] = 39
            mixed = list(expected)
            mixed[absent] = 10
            wrong_key = list(expected)
            wrong_key[2] = 100 if frame == "locked" else 0
            wrong_note = list(expected)
            wrong_note[3] = 80 if frame == "locked" else 0
            for value in (None, [], too_few, mixed, wrong_key, wrong_note,
                          [True, *expected[1:]], [-1, *expected[1:]],
                          [float(expected[0]), *expected[1:]]):
                with self.subTest(frame=frame, value=value):
                    broken = dict(states)
                    if value is None:
                        del broken[frame]
                    else:
                        broken[frame] = value
                    target.write_text(json.dumps({**report, "native_door_state_pixels": broken}))
                    with self.assertRaisesRegex(ValueError, "door state"):
                        verify_reference("lighthouse", self.game, self.evidence)
        for value in (None, [], {}, {**states, "unexpected": [100, 0, 0, 0]}):
            with self.subTest(states=value):
                target.write_text(json.dumps({**report, "native_door_state_pixels": value}))
                with self.assertRaisesRegex(ValueError, "door state"):
                    verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps(report))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_observed_repeat_dialogue_and_dismissal(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        verify_reference("lighthouse", self.game, self.evidence)
        for field, invalid_values in (
                ("repeated_reward_caption_ink", (None, 0, 39, True, 120.0, -1)),
                ("repeated_reward_dismissed_ink", (None, 10, True, 0.0, -1))):
            for value in invalid_values:
                with self.subTest(field=field, value=value):
                    broken = dict(report)
                    if value is None:
                        del broken[field]
                    else:
                        broken[field] = value
                    target.write_text(json.dumps(broken))
                    with self.assertRaisesRegex(ValueError, field):
                        verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps({**report, "repeated_reward_caption_ink": 40,
                                      "repeated_reward_dismissed_ink": 9}))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_hidden_reward_until_real_npc_talk(self):
        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for field in ("reward_start_scene_pixels", "reward_start_inventory_pixels",
                      "reward_pretalk_scene_pixels", "reward_pretalk_inventory_pixels",
                      "reward_scene_pixels", "repeated_reward_scene_pixels"):
            for value in (None, 10, -1, False, 0.0):
                with self.subTest(field=field, value=value):
                    broken = dict(report)
                    if value is None:
                        del broken[field]
                    else:
                        broken[field] = value
                    target.write_text(json.dumps(broken))
                    with self.assertRaisesRegex(ValueError, field):
                        verify_reference("lighthouse", self.game, self.evidence)
        target.write_text(json.dumps({**report, "reward_pretalk_inventory_pixels": 9}))
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_single_reward_and_both_clean_exits(self):
        self.lighthouse()
        target = self.evidence / "gameplay" / "dialogue-report.json"
        report = json.loads(target.read_text())
        for field, invalid in (("reward_inventory_pixels", 0), ("repeated_inventory_pixels", 200),
                               ("uninterrupted_native_ending_exit_code", 1),
                               ("loaded_native_ending_exit_code", False)):
            with self.subTest(field=field):
                target.write_text(json.dumps({**report, field: invalid}))
                with self.assertRaises(ValueError):
                    verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_requires_actual_native_save_and_ending(self):
        self.lighthouse()
        self.report("gameplay", passed=True, native_game_ended=True,
                    native_loaded_continued_to_end=True)
        with self.assertRaises(ValueError):
            verify_reference("lighthouse", self.game, self.evidence)

    def test_run_context_cannot_be_reused_for_another_revision_or_attempt(self):
        self.professor()
        context = {"GITHUB_SHA": "a" * 40, "GITHUB_RUN_ID": "42",
                   "GITHUB_RUN_ATTEMPT": "1", "GITHUB_JOB": "reference-native",
                   "ADVENTURE_STUDIO_SCUMMC_REVISION": "b" * 40}
        with patch.dict("os.environ", context, clear=True):
            record_linked_game(self.game, self.evidence)
            result = verify_reference("professor", self.game, self.evidence)
            self.assertEqual(result["run_context"], context)
        for key in context:
            with self.subTest(key=key), patch.dict("os.environ", {**context, key: "different"}, clear=True):
                with self.assertRaises(ValueError):
                    verify_reference("professor", self.game, self.evidence)

    def test_lighthouse_browser_click_respects_gradio_scale_down_and_rounding(self):
        from gradio_browser_lighthouse import screen_image_point

        # The image element can be larger than its actual centered image.
        # Gradio 6.32 rounds the click to an integer native image pixel.
        self.assertEqual(screen_image_point(
            (0, 0, 960, 300), (640, 200), (168, 130)), (328, 180))
        self.assertEqual(screen_image_point(
            (20.25, 100.5, 960, 300), (640, 200), (168, 130)), (348, 280))
        self.assertEqual(screen_image_point(
            (0, 0, 320, 100), (640, 200), (168, 130)), (84, 65))
        with self.assertRaisesRegex(ValueError, "not reachable"):
            screen_image_point((0, 0, 320, 100), (640, 200), (169, 130))
        with self.assertRaisesRegex(ValueError, "outside image"):
            screen_image_point((0, 0, 960, 300), (640, 200), (640, 130))

    def test_lighthouse_browser_preflight_invalidates_previous_success_reports(self):
        # Core CI has no Playwright dependency. Preflight must be testable
        # before importing the optional browser driver.
        from gradio_browser_lighthouse import run

        browser_report = self.evidence / "browser-report.json"
        final_report = self.evidence / "reference-report.json"
        for report in (browser_report, final_report):
            report.write_text('{"passed": true}', encoding="utf-8")
        with self.assertRaises(FileNotFoundError):
            run(self.root / "missing.studio.json", self.evidence, self.root / "scummc")
        self.assertFalse(browser_report.exists())
        self.assertFalse(final_report.exists())

    def test_new_record_invalidates_previous_reference_report_even_on_failure(self):
        target = self.evidence / "reference-report.json"
        target.write_text(json.dumps({"reference": "lighthouse", "verified_replays": ["gameplay"]}))
        record_linked_game(self.game, self.evidence)
        self.assertFalse(target.exists())
        target.write_text(json.dumps({"reference": "lighthouse", "verified_replays": ["gameplay"]}))
        (self.game / "tentacle.000").unlink()
        with self.assertRaises(ValueError):
            record_linked_game(self.game, self.evidence)
        self.assertFalse(target.exists())

    def test_failed_record_cannot_reuse_previous_build_identity(self):
        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        resource = self.game / "tentacle.000"
        original = resource.read_bytes()
        resource.unlink()
        with self.assertRaises(ValueError):
            record_linked_game(self.game, self.evidence)
        resource.write_bytes(original)
        self.assertFalse((self.evidence / "linked-before.json").exists())
        self.assertFalse((self.evidence / "run-context.json").exists())
        with self.assertRaises(ValueError):
            verify_reference("lighthouse", self.game, self.evidence)
        record_linked_game(self.game, self.evidence)
        verify_reference("lighthouse", self.game, self.evidence)

    def test_failed_record_publication_cannot_leave_valid_identity(self):
        from os import replace

        self.lighthouse()
        verify_reference("lighthouse", self.game, self.evidence)
        linked = self.evidence / "linked-before.json"
        context = self.evidence / "run-context.json"
        expected_entries = set(self.evidence.iterdir()) - {linked, context}

        def reject_linked_publication(source, destination):
            if Path(destination) == linked:
                self.assertFalse(linked.exists())
                self.assertTrue(context.is_file())
                self.assertEqual(json.loads(Path(source).read_text()),
                                 {name: hashlib.sha256((self.game / name).read_bytes()).hexdigest()
                                  for name in ("tentacle.000", "tentacle.001", "game-goal.json")})
                raise OSError("record publication failed")
            replace(source, destination)

        with patch("adventure_studio.reference_acceptance.os.replace",
                   side_effect=reject_linked_publication):
            with self.assertRaisesRegex(OSError, "record publication failed"):
                record_linked_game(self.game, self.evidence)
        self.assertEqual(set(self.evidence.iterdir()), expected_entries)
        with self.assertRaises(ValueError):
            verify_reference("lighthouse", self.game, self.evidence)
        record_linked_game(self.game, self.evidence)
        self.assertEqual(set(self.evidence.iterdir()), expected_entries | {linked, context})
        verify_reference("lighthouse", self.game, self.evidence)

    def test_lighthouse_cli_reverification_invalidates_previous_success(self):
        from adventure_studio.reference_acceptance import main

        self.lighthouse()
        target = self.evidence / "reference-report.json"
        argv = ["reference_acceptance", "verify", "lighthouse", str(self.game), str(self.evidence)]
        with patch("sys.argv", argv):
            self.assertEqual(main(), 0)
            self.assertEqual(json.loads(target.read_text())["verified_replays"], ["gameplay"])
            (self.evidence / "gameplay" / "dialogue-report.json").unlink()
            with self.assertRaises(ValueError):
                main()
            self.assertFalse(target.exists())

    def test_lighthouse_cli_failed_publication_leaves_no_success_or_temporary_report(self):
        from adventure_studio.reference_acceptance import main

        self.lighthouse()
        target = self.evidence / "reference-report.json"
        argv = ["reference_acceptance", "verify", "lighthouse", str(self.game), str(self.evidence)]
        with patch("sys.argv", argv):
            self.assertEqual(main(), 0)
            expected_entries = set(self.evidence.iterdir()) - {target}

            def reject_publication(source, destination):
                self.assertEqual(Path(destination), target)
                self.assertFalse(target.exists())
                self.assertEqual(json.loads(Path(source).read_text())["verified_replays"], ["gameplay"])
                raise OSError("publication failed")

            with patch("adventure_studio.reference_acceptance.os.replace", side_effect=reject_publication):
                with self.assertRaisesRegex(OSError, "publication failed"):
                    main()
            self.assertFalse(target.exists())
            self.assertEqual(set(self.evidence.iterdir()), expected_entries)
            self.assertEqual(main(), 0)
            self.assertEqual(set(self.evidence.iterdir()), expected_entries | {target})

    def test_missing_initial_resource_rejected(self):
        (self.game / "tentacle.000").unlink()
        with self.assertRaises(ValueError):
            record_linked_game(self.game, self.evidence)


if __name__ == "__main__":
    unittest.main()
