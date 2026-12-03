"""L10.2b: guarded variants extend, but do not replace, native WalkTo."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import passage_symbol
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, export_document, parse_document
from adventure_studio.story import Puzzle
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, replace_sequence_step, sequence_choices,
)
from test_story_to_scumm import small_story


def authored_alternatives(story, room, exit_id):
    raw = append_sequence_step(
        canonical_json(compile_story_to_scumm(story)), room, exit_id, "WalkTo",
        "Warten", None, None, None, 1, condition_target="var:PassMode", condition_state=1,
    )
    marker = f"{room}|{exit_id}|WalkTo|"
    first, = (identity for _, identity in sequence_choices(raw) if identity.startswith(marker))
    alternatives = duplicate_sequence_variant(raw, first, "var:PassMode", 2)
    second, = (identity for _, identity in sequence_choices(alternatives)
               if identity.startswith(marker) and identity != first)
    return replace_sequence_step(alternatives, second, 0, "Warten", None, None, None, 2)


def rendered_walk(raw, room_name, exit_id):
    document = parse_document(raw)
    room = next(item for item in document.rooms if item.name == room_name)
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        export_document(document, root)
        source = inject_interaction_sequences(
            (root / f"{room_name}.scc").read_text(), room_name,
            document.interaction_sequences, document.actors, document.costumes, room,
        )
    return source.split(f"    object {exit_id} {{", 1)[1].split("\n    object ", 1)[0].split(
        "case WalkTo:", 1)[1]


class WalkToGuardAlternativeTests(unittest.TestCase):
    def test_alternatives_share_one_final_story_traversal(self):
        base = small_story()
        story = replace(base, items=(base.items[1],),
                        puzzles=(Puzzle("Visit", "Visit", "Tavern", (), "Shed"),
                                 Puzzle("Finish", "Finish", "Tavern", (), "Shed")),
                        final_puzzle_id="Finish")
        raw = authored_alternatives(story, "Tavern", "DoorRouteFinish")
        story_raw = canonical_story_json(story)
        self.assertEqual(parse_studio_project(canonical_studio_project(story_raw, raw)),
                         (story_raw, raw))
        walk = rendered_walk(raw, "Tavern", "DoorRouteFinish")
        flag = passage_symbol("Tavern::DoorRouteFinish") + " = 1;"
        self.assertEqual(walk.count("startRoom(Shed);"), 1)
        self.assertEqual(walk.count(flag), 1)
        for seconds in (1, 2):
            self.assertLess(walk.index(f"delaySeconds({seconds});"), walk.index(flag))
        self.assertLess(walk.index(flag), walk.index("startRoom(Shed);"))
        self.assertLess(walk.index("else { return; }"), walk.index(flag))
        self.assertNotIn("shutdown();", walk)

    def test_walk_alternatives_cannot_bypass_existing_return_guard(self):
        example = Path(__file__).resolve().parents[1] / "examples/room_graph_cycle_story.json"
        story = parse_story_document(example.read_text(encoding="utf-8"))
        game = compile_story_to_scumm(story)
        room, hotspot = next((room, hotspot) for room in game.rooms for hotspot in room.hotspots
                             if hotspot.return_of is not None)
        raw = authored_alternatives(story, room.name, hotspot.id)
        walk = rendered_walk(raw, room.name, hotspot.id)
        original_guard = f"if(!{passage_symbol(hotspot.return_of)}) return;"
        self.assertLess(walk.index(original_guard), walk.index("ASGameVar_PassMode"))
        self.assertEqual(walk.count(f"startRoom({hotspot.exit_destination});"), 1)
