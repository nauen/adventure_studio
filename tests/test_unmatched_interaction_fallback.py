"""Existing fallback routing can handle the gap between guarded alternatives."""
from pathlib import Path
import tempfile
import unittest

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences, inject_guarded_verb_fallback
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, interaction_fallback_context,
    sequence_choices, set_interaction_fallback, set_sequence_condition,
)

ACTION = "Workshop|Back2|Pull"
TARGET = "native:inventory-count:Ego"
CALL = "ResRoom::ASGuardFallback(vrb, objA, objB, 0);"


class UnmatchedInteractionFallbackTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = append_sequence_step(raw, "Workshop", "Back2", "Pull",
                                       "Gesprochene Zeile", None, None, None, None, subtitle="MATCHED")

    def author_guard(self):
        raw = set_sequence_condition(self.raw, ACTION, TARGET, 4, operator=">=")
        key = next(choice for _, choice in sequence_choices(raw) if choice.startswith(ACTION + "|"))
        return raw, key

    def render(self, raw):
        document = parse_document(raw)
        room = next(room for room in document.rooms if room.name == "Workshop")
        return inject_interaction_sequences(scummc_room_source(room), room.name,
                                            document.interaction_sequences, document.actors,
                                            document.costumes, room)

    def test_explicit_miss_reuses_default_without_changing_saved_legacy_projects(self):
        raw, key = self.author_guard()
        self.assertNotIn(CALL, self.render(raw))
        loaded = interaction_fallback_context(raw, key)
        updated = set_interaction_fallback(raw, key, True, loaded)
        native = self.render(updated)
        self.assertEqual(native.count(CALL), 1)
        self.assertIn(f"if(!(getInventoryCount(VAR_EGO) >= 4)) {{ {CALL} return; }}", native)
        self.assertEqual(canonical_json(parse_document(updated)), updated)
        self.assertTrue(interaction_fallback_context(updated, key)[-1])
        with self.assertRaisesRegex(ValueError, "geändert"):
            set_interaction_fallback(updated, key, False, loaded)
        self.assertEqual(set_interaction_fallback(updated, key, False,
                         interaction_fallback_context(updated, key)), raw)

    def test_one_missing_case_after_all_matches_and_explicit_otherwise_has_priority(self):
        raw, key = self.author_guard()
        raw = duplicate_sequence_variant(raw, key, TARGET, 1, operator="<=")
        raw = set_interaction_fallback(raw, key, True, interaction_fallback_context(raw, key))
        native = self.render(raw)
        self.assertEqual(native.count(CALL), 1)
        self.assertGreater(native.index(CALL), native.index("getInventoryCount(VAR_EGO) <= 1"))
        self.assertTrue(all(i.fallback_when_unmatched for i in parse_document(raw).interaction_sequences
                            if (i.room, i.hotspot_id, i.verb) == ("Workshop", "Back2", "Pull")))
        raw = set_sequence_condition(raw, key, None, 0)
        self.assertIsNone(interaction_fallback_context(raw, key))
        self.assertNotIn(CALL, self.render(raw))

    def test_fallback_dispatch_preserves_per_object_then_per_game_semantics(self):
        source = "    script keyboardHandler(int key) {\n"
        header = "room ResRoom {\n"
        with_object, declaration = inject_guarded_verb_fallback(source, header, object_fallback=True)
        self.assertLess(with_object.index("startObject(2,objA,ASUnhandledObjectAction"),
                        with_object.index("defaultAction(vrb, targetActor ? targetActor : objA, objB)"))
        self.assertIn("return;", with_object)
        self.assertIn("script ASGuardFallback(int vrb, int objA, int objB, int targetActor);", declaration)
        without_object, _ = inject_guarded_verb_fallback(source, header, object_fallback=False)
        self.assertNotIn("ASUnhandledObjectAction", without_object)
