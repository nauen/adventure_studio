from pathlib import Path
import subprocess
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, author_room_box_connections, author_room_walkbox,
    duplicate_sequence_variant, sequence_condition_fields,
    set_sequence_condition,
)
from adventure_studio.studio_walkbox_lifecycle import remove_room_walkbox
from adventure_studio.studio_walkbox_predicate_choices import (
    walkbox_condition_choices, walkbox_condition_target,
)
from station_assigned_walkbox_fixture_contract import prepare

BOX = "native:actor-geometrically-in-walkbox:SpeakerRobot"
ACTION = "Service|StatusPanel|Open"


class GeometricWalkboxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = append_sequence_step(prepare(original), "Service", "StatusPanel", "Open",
                                       "Objektzustand setzen", None, None, "StatusPanel", 0)

    def test_roundtrip_compiler_complement_and_room_test(self):
        raw = set_sequence_condition(self.raw, ACTION, BOX+":2", 1)
        key = f"{ACTION}|{BOX}:2|1"
        self.assertEqual(sequence_condition_fields(raw, key), (BOX+":2", 1))
        raw = duplicate_sequence_variant(raw, key, BOX+":2", 0)
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc), raw)
        room = next(r for r in doc.rooms if r.name == "Service")
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors,
                                             doc.costumes, room, doc.sound_assets)
        native = "(getActorRoom(SpeakerRobot) == VAR_ROOM && isActorInBox(SpeakerRobot, 2))"
        self.assertIn(f"if({native})", source)
        self.assertIn(f"if(!{native})", source.replace("else if", "if"))

    def test_polygon_queries_are_not_disjoint_assignments(self):
        raw = set_sequence_condition(self.raw, ACTION, BOX+":2", 1)
        key = f"{ACTION}|{BOX}:2|1"
        for target in (BOX+":1", "native:actor-in-current-room:SpeakerRobot",
                       "native:actor-on-walkbox:SpeakerRobot:1"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, "overlapping"):
                duplicate_sequence_variant(raw, key, target, 1)
        self.assertIsNotNone(duplicate_sequence_variant(raw, key, "native:actor-in-current-room:SpeakerRobot", 0))

    def test_proven_geometrically_separate_boxes_can_choose_different_variants(self):
        raw = author_room_box_connections(self.raw, "Service", "")
        raw = author_room_walkbox(raw, "Service", 1, "8,75;150,75;150,144;8,144")
        raw = set_sequence_condition(raw, ACTION, BOX+":2", 1)
        key = f"{ACTION}|{BOX}:2|1"
        two = duplicate_sequence_variant(raw, key, BOX+":1", 1)
        self.assertEqual(sequence_condition_fields(two, f"{ACTION}|{BOX}:1|1"), (BOX+":1", 1))

    def test_incompatible_selected_compiler_leaves_existing_game_intact(self):
        raw = set_sequence_condition(self.raw, ACTION, BOX+":2", 1)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            game, build, upstream = (root/name for name in ("game", "build", "upstream"))
            for directory in (game, build, upstream):
                directory.mkdir()
            (build/"project.json").write_text(raw)
            (game/"tentacle.000").write_bytes(b"existing index")
            (game/"tentacle.001").write_bytes(b"existing data")
            compiler = upstream/"scc"
            compiler.touch(mode=0o755)
            calls = []
            def reject(args, **kw):
                calls.append(args)
                raise subprocess.CalledProcessError(
                    1, args, stderr="Function isActorInBox needs 1 args, 2 found.")
            with self.assertRaisesRegex(ValueError, "Studio-v6-Compilerprofil"):
                compile_story_game(build, upstream, game, runner=reject)
            self.assertEqual(len(calls), 1)
            self.assertEqual(Path(calls[0][-1]).name, "probe.scc")
            self.assertEqual((game/"tentacle.000").read_bytes(), b"existing index")
            self.assertEqual((game/"tentacle.001").read_bytes(), b"existing data")

    def test_editor_selection_and_shared_lifecycle(self):
        doc = parse_document(self.raw)
        token = walkbox_condition_choices(doc, "Service")[1][1]
        with self.assertRaises(ValueError):
            walkbox_condition_target(doc, BOX, token, "Airlock")
        raw = set_sequence_condition(
            self.raw, ACTION, walkbox_condition_target(doc, BOX, token, "Service"), 1)
        with self.assertRaisesRegex(ValueError, "Walkbox 2"):
            remove_room_walkbox(raw, "Service", 2)
        smaller = remove_room_walkbox(raw, "Service", 1)
        self.assertEqual(sequence_condition_fields(smaller, f"{ACTION}|{BOX}:1|1"), (BOX+":1", 1))
