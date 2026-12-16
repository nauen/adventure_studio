"""Names resolve to the correct active COST slot, not a cell or COUNT marker."""
from types import SimpleNamespace
import unittest

from adventure_studio.scumm_costume import CostumeAnimation
from adventure_studio.scumm_native_predicates import (
    ActorCurrentAnimationPredicate, native_predicate_dict, native_predicate_source, native_predicate_target,
)


class ActorAnimationOperandTest(unittest.TestCase):
    def setUp(self):
        self.costumes = {
            "WorkCoat": SimpleNamespace(animations=(
                CostumeAnimation("gesture", (), 24), CostumeAnimation("overheadAlias", (), 56),
                CostumeAnimation("preview", (), None))),
            "Disguise": SimpleNamespace(animations=(CostumeAnimation("wave", (), 24),)),
        }

    def source(self, predicate):
        return native_predicate_source(predicate, (), actor_ids=("Guide",), costume_ids=self.costumes)

    def test_native_scope_requires_matching_costume_even_when_slots_match(self):
        on = ActorCurrentAnimationPredicate("Guide", "WorkCoat", "gesture", True)
        alternate = ActorCurrentAnimationPredicate("Guide", "Disguise", "wave", True)
        expression = self.source(on)
        self.assertIn("getActorRoom(Guide) == VAR_ROOM", expression)
        self.assertIn("getActorCostume(Guide) == ResRoom::WorkCoatCost", expression)
        self.assertIn("getActorFrame(Guide) == 24", expression)
        self.assertEqual(self.source(alternate), expression.replace("WorkCoatCost", "DisguiseCost"))

    def test_negative_is_exact_complement_including_costume_and_room(self):
        on = ActorCurrentAnimationPredicate("Guide", "WorkCoat", "gesture", True)
        off = ActorCurrentAnimationPredicate("Guide", "WorkCoat", "gesture", False)
        self.assertEqual(self.source(off), "!" + self.source(on))
        self.assertEqual(native_predicate_target(on), "native:actor-current-animation:Guide:WorkCoat:gesture")
        self.assertEqual(native_predicate_dict(off), {"kind":"actor-current-animation", "subject":"Guide",
                          "costume":"WorkCoat", "animation":"gesture", "want":False})

    def test_missing_role_alias_and_unnumbered_costume_track_fail_closed(self):
        for name in ("overheadAlias", "preview", "missing"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Kostümanimation"):
                self.source(ActorCurrentAnimationPredicate("Guide", "WorkCoat", name, True))
