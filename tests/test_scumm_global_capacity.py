"""Global variable declarations grow with the author project, not the demo."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_project import (
    InteractionSequence, SetGameVariableStep, canonical_json, game_variable_names, parse_document,
)
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VAR = "ZZWindowPermit"


def seed_128_variables(native):
    document = parse_document(native)
    names = {f"CapacityFixture{i:03}" for i in range(128 - len(game_variable_names(document)))}
    fixture = InteractionSequence(ROOM, PANEL, "Pull",
                                  tuple(SetGameVariableStep(name, index + 1)
                                        for index, name in enumerate(sorted(names))))
    return canonical_json(replace(document, interaction_sequences=(*document.interaction_sequences, fixture)))


class ScummGlobalCapacityTest(unittest.TestCase):
    def test_129th_ordinary_variable_roundtrips_with_its_native_symbol(self):
        with TemporaryDirectory() as work:
            story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        native = seed_128_variables(native)
        self.assertEqual(len(game_variable_names(parse_document(native))), 128)
        updated = append_sequence_step(native, ROOM, PANEL, "Open", "Spielvariable setzen",
                                       None, None, f"var:{VAR}", 9)
        restored_story, restored = parse_studio_project(canonical_studio_project(story, updated))
        self.assertEqual(story, restored_story)
        composed = parse_document(compose_story_project(restored_story, restored))
        names = game_variable_names(composed)
        self.assertEqual(len(names), 129)
        self.assertEqual(names[-1], VAR)
        room = next(room for room in composed.rooms if room.name == ROOM)
        target = next(h for h in room.hotspots if h.id == PANEL)
        conflict = replace(room, hotspots=(*room.hotspots, replace(target, id=f"ASGameVar_{VAR}")))
        with self.assertRaisesRegex(ValueError, "Native game-variable symbol"):
            canonical_json(replace(composed, rooms=tuple(
                conflict if original == room else original for original in composed.rooms)))
