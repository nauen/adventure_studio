"""User-visible traversal denial and the Story input swap that keeps staging."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_assets import scummc_room_source, inventory_use_sources
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import (
    canonical_json, parse_document, InteractionSequence, VoiceLineStep, OBJECT_FALLBACK_VERB,
)
from adventure_studio.story import Chapter, Scene, Item, Puzzle, Story
from adventure_studio.story_document import canonical_story_json
from adventure_studio.studio_service import change_puzzle
from adventure_studio.studio_sequences import (
    _identity, compose_story_project, interaction_fallback_context, set_interaction_fallback,
    stage_story_reward, story_reward_staging_choices,
)


class PlayerFeedbackTest(unittest.TestCase):
    def _guarded(self, variants):
        story = Story(
            (Chapter("Chapter", "Chapter", "A chapter"),),
            (Scene("Hall", "Chapter", "Hall", "A room"), Scene("Lab", "Chapter", "Lab", "A lab")),
            (), (Item("Badge", "Badge", "Permit", "Hall", keep_unreferenced=True),
                 Item("Key", "Key", "Reward", "Lab")),
            (Puzzle("Access", "Access", "Hall", (), opens_scene_id="Lab"),
             Puzzle("Goal", "Solved", "Lab", ("Key",))), "Hall", "Goal",
        )
        doc = parse_document(compose_story_project(canonical_story_json(story)))
        guard = InteractionSequence("Hall", "DoorRouteAccess", "WalkTo",
                    (VoiceLineStep(None, "You may pass."),),
                    condition_hotspot_id="Badge", condition_state=0, requires_inventory=("Badge",))
        guards = (guard, replace(guard, condition_state=1)) if variants else (guard,)
        fallback = InteractionSequence("Hall", "DoorRouteAccess", OBJECT_FALLBACK_VERB,
                                      (VoiceLineStep(None, "Carry your badge."),))
        raw = canonical_json(replace(doc, interaction_sequences=
                             (*doc.interaction_sequences, *guards, fallback)))
        return raw, _identity(guard)

    def _native_walk(self, raw):
        document = parse_document(raw)
        room = document.rooms[0]
        source = inject_interaction_sequences(
            scummc_room_source(room), room.name, document.interaction_sequences,
            document.actors, document.costumes, room, inventory_rooms=document.rooms,
        )
        # The authorable explicit fallback remains a normal object verb.
        self.assertIn("case ASUnhandledObjectAction:", source)
        self.assertIn('egoSay("Carry your badge.");', source)
        body = source[source.index("    object DoorRouteAccess {"):]
        return body[body.index("        case WalkTo:"):body.index("    local script entry()")]

    def test_denial_feedback_is_opt_in_and_returns_before_single_traversal(self):
        for variants in (False, True):
            with self.subTest(variants=variants):
                raw, identity = self._guarded(variants)
                previous = self._native_walk(raw)
                self.assertNotIn("ASGuardFallback", previous)
                context = interaction_fallback_context(raw, identity)
                self.assertIsNotNone(context)
                changed = set_interaction_fallback(raw, identity, True, context)
                body = self._native_walk(changed)
                denial = "ResRoom::ASGuardFallback(vrb, objA, objB, 0); return;"
                inventory = "if(getObjectOwner(Badge) != VAR_EGO) { " + denial + " }"
                self.assertEqual(body.count(inventory), 2 if variants else 1)
                if variants:
                    self.assertIn("else { " + denial + " }", body)
                else:
                    self.assertIn("if(!(getObjectState(Badge) == 0)) { " + denial + " }", body)
                self.assertEqual(body.count("startRoom(Lab);"), 1)
                self.assertLess(body.rindex(denial), body.index("startRoom(Lab);"))
                self.assertIn('egoSay("You may pass.");', body)
                context = interaction_fallback_context(changed, identity)
                self.assertEqual(set_interaction_fallback(changed, identity, False, context), raw)

    def test_primary_item_swap_keeps_authored_reward_stage_and_rejects_lost_requirement(self):
        story = Story(
            (Chapter("Chapter", "Chapter", "A chapter"),),
            (Scene("Signal", "Chapter", "Signal", "An office"),), (),
            (Item("Plate", "Plate", "The clue", "Signal"),
             Item("Fuse", "Fuse", "The tool", "Signal"),
             Item("Key", "Key", "The reward", "Signal", given_by_puzzle="Radio")),
            (Puzzle("Radio", "Radio is on", "Signal", ("Plate", "Fuse")),
             Puzzle("Goal", "Solved", "Signal", ("Key",))), "Signal", "Goal",
        )
        source = canonical_story_json(story)
        raw = compose_story_project(source)
        stage = story_reward_staging_choices(raw)[0][1]
        raw, _ = stage_story_reward(raw, stage, "The rescue has succeeded.")
        before = parse_document(raw)
        authored = next(q for q in before.interaction_sequences if _identity(q) == stage)
        edited = change_puzzle(source, "Radio", "Fuse fitted", ("Fuse", "Plate"),
                               "Radio", "The wiring needs a fuse.").story_json
        result = compose_story_project(edited, raw)
        after = parse_document(result)
        radio = next(q for q in after.interaction_sequences if q.hotspot_id == "DoorLocalRadio")
        self.assertEqual(radio, replace(authored, use_item_id="Fuse"))
        rule = next(r for r in after.rooms[0].use_rules if r.target_id == "DoorLocalRadio")
        old_rule = next(r for r in before.rooms[0].use_rules if r.target_id == "DoorLocalRadio")
        self.assertEqual(rule, replace(old_rule, item_id="Fuse", requires_inventory=("Plate",),
                                      response="Fuse fitted"))
        self.assertEqual(result, compose_story_project(edited, result))
        incomplete = change_puzzle(source, "Radio", "Fuse fitted", ("Fuse",),
                                   "Radio", "The wiring needs a fuse.").story_json
        with self.assertRaisesRegex(ValueError, "Story changed native Use sequence requirements"):
            compose_story_project(incomplete, raw)

    def test_carried_clue_with_explicit_miss_is_a_two_noun_use_operand(self):
        story = Story(
            (Chapter("Chapter", "Chapter", "A chapter"),),
            (Scene("Signal", "Chapter", "Signal", "An office"),), (),
            (Item("Plate", "Plate", "The clue", "Signal"),
             Item("Fuse", "Fuse", "The tool", "Signal"),
             Item("Key", "Key", "The reward", "Signal", given_by_puzzle="Radio")),
            (Puzzle("Radio", "Radio is on", "Signal", ("Fuse", "Plate")),
             Puzzle("Goal", "Solved", "Signal", ("Key",))), "Signal", "Goal",
        )
        model = parse_document(compose_story_project(canonical_story_json(story)))
        room = model.rooms[0]
        self.assertIn(("Signal","Fuse"), inventory_use_sources(model.rooms))
        self.assertNotIn(("Signal","Plate"), inventory_use_sources(model.rooms))
        room = replace(room, hotspots=tuple(
            replace(h, use_miss_text="Fit the fuse.") if h.id=="DoorLocalRadio" else h
            for h in room.hotspots))
        sources=inventory_use_sources((room,))
        self.assertIn(("Signal","Plate"), sources)
        text=scummc_room_source(room,use_source_ids={item for owner,item in sources if owner==room.name},
                                classic_presentation=model.classic_presentation)
        plate=text.split("    object Plate {",1)[1].split("    object ",1)[0]
        radio=text.split("    object DoorLocalRadio {",1)[1].split("    object ",1)[0]
        self.assertIn("case Preposition:",plate)
        self.assertIn("objB == Fuse",radio)
        self.assertIn("getObjectOwner(Plate) == VAR_EGO",radio)
        self.assertIn("Fit the fuse.",radio)


if __name__ == "__main__":
    unittest.main()
