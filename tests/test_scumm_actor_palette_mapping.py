"""Resolve authored COST slots from the same packed frames that are exported."""

from dataclasses import replace
import unittest

from adventure_studio.scumm_actor_palette_mapping import (
    ActorPaletteStep, costume_palette_slot_map, resolve_actor_palette_operands,
)
from adventure_studio.scumm_costume_probe import gesture_fixture


class ActorPaletteMappingTest(unittest.TestCase):
    def test_packed_duplicate_colors_share_one_operational_slot(self):
        cost = gesture_fixture()
        frame = replace(cost.frames[0], width=3, height=1, pixels=b"\0\1\2")
        original = replace(cost, frames=(frame,))
        packed = replace(original, frames=(replace(frame, pixels=b"\0\5\5"),))
        self.assertEqual(costume_palette_slot_map(original, packed), {1: 5, 2: 5})
        room = ((0, 0, 0), (200, 55, 60), (4, 5, 6))
        self.assertEqual(resolve_actor_palette_operands(
            ActorPaletteStep("Technikerin", 1, 1), original, packed, room, room), (5, 1))
        self.assertEqual(resolve_actor_palette_operands(
            ActorPaletteStep("Technikerin", 2, None), original, packed, room, room), (5, 255))

    def test_stale_indices_and_unsafe_255_do_not_silently_change_the_actor(self):
        cost = gesture_fixture()
        frame = replace(cost.frames[0], width=2, height=1, pixels=b"\0\1")
        original = replace(cost, frames=(frame,))
        with self.assertRaisesRegex(ValueError, "verschwunden|ungenutzt"):
            resolve_actor_palette_operands(ActorPaletteStep("NPC", 2, None),
                                           original, original, ((0, 0, 0),), ((0, 0, 0),))
        with self.assertRaisesRegex(ValueError, "überschrieben"):
            resolve_actor_palette_operands(ActorPaletteStep("NPC", 1, 0),
                                           original, original, ((1, 2, 3),), ((3, 2, 1),))
        with self.assertRaisesRegex(ValueError, "255"):
            ActorPaletteStep("NPC", 1, 255)
        with self.assertRaisesRegex(ValueError, "Frame"):
            costume_palette_slot_map(original, replace(original, frames=()))

    def test_native_shadow_operand_is_not_an_index_into_the_authored_room_palette(self):
        cost = gesture_fixture()
        frame = replace(cost.frames[0], width=2, height=1, pixels=b"\0\1")
        original = replace(cost, frames=(frame,))
        self.assertEqual(resolve_actor_palette_operands(
            ActorPaletteStep("NPC", 1, 13), original, original, ((0, 0, 0),), ((0, 0, 0),)),
            (1, 13))

    def test_room_color_inside_costume_bank_is_valid_if_the_export_preserves_it(self):
        cost = gesture_fixture()
        frame = replace(cost.frames[0], width=2, height=1, pixels=b"\0\1")
        original = replace(cost, frames=(frame,))
        allowed = tuple((index, index, 0) for index in range(32))
        self.assertEqual(resolve_actor_palette_operands(ActorPaletteStep("NPC", 1, 21),
                         original, original, allowed, allowed), (1, 21))
        with self.assertRaisesRegex(ValueError, "nicht vorhanden"):
            resolve_actor_palette_operands(ActorPaletteStep("NPC", 1, 40),
                                           original, original, allowed, allowed)


class ActorPaletteSequenceTest(unittest.TestCase):
    def test_authored_slot_roundtrips_and_native_skip_uses_the_same_remap_and_reset(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import (
            ActorAsset, DelayStep, InteractionSequence, _align_costume_room_palettes,
            canonical_json, parse_document,
        )
        from test_palette_demo import PaletteDemoTests

        game = PaletteDemoTests.game()
        room = game.rooms[0]
        colors = (*room.palette, *((9, 8, 7),) * (18 - len(room.palette)))
        room = replace(room, palette=colors)
        costume = gesture_fixture()
        local = min({p for frame in costume.frames for p in frame.pixels} - {0})
        actor = ActorAsset("Guard", costume.name, room.name, 50, 80, "E")
        authored = InteractionSequence(room.name, "Door", "Pull", (
            ActorPaletteStep(actor.id, local, 17), DelayStep(1), ActorPaletteStep(actor.id, local, None)
        ), skippable=True)
        project = replace(game, rooms=(room, *game.rooms[1:]), costumes=(costume,),
                          actors=(actor,), interaction_sequences=(authored,))
        from adventure_studio.studio_sequences import (
            ACTOR_PALETTE_KIND, append_sequence_step, append_selected_sequence_step,
            sequence_step_fields, set_sequence_skippable,
        )
        empty = canonical_json(replace(project, interaction_sequences=()))
        identity = f"{room.name}|Door|Pull"
        edited = append_sequence_step(empty, room.name, "Door", "Pull", ACTOR_PALETTE_KIND,
                                      actor.id, None, None, local, x=17)
        edited = append_selected_sequence_step(edited, identity, "Warten", None, None, None, 1)
        edited = append_selected_sequence_step(edited, identity, ACTOR_PALETTE_KIND,
                                               actor.id, None, None, local, x=-1)
        edited = set_sequence_skippable(edited, identity, True)
        self.assertEqual(parse_document(edited), project)
        self.assertEqual(sequence_step_fields(edited, identity, 2)[:6],
                         (ACTOR_PALETTE_KIND, actor.id, None, None, local, -1))
        saved = canonical_json(project)
        self.assertEqual(parse_document(saved), project)
        rooms, packed = _align_costume_room_palettes(project)
        self.assertEqual(rooms[0].palette[17], colors[17])
        native_slot = costume_palette_slot_map(costume, packed[0])[local]
        self.assertNotEqual(native_slot, local)
        from adventure_studio.scumm_project import actor_palette_export_sequences
        sequences = actor_palette_export_sequences(project)
        script = inject_interaction_sequences(scummc_room_source(room), room.name, sequences,
                                              project.actors, project.costumes, room)
        normal, marker, escaped = script.partition("} override {")
        self.assertTrue(marker)
        recolor = f"setActorPalette({native_slot},17);"
        reset = f"setActorPalette({native_slot},255);"
        self.assertLess(normal.index(recolor), normal.index(reset))
        self.assertNotIn(recolor, escaped)
        self.assertIn(reset, escaped)
        self.assertIn("getActorRoom(Guard) == VAR_ROOM", normal)
        self.assertIn("getActorRoom(Guard) == VAR_ROOM", escaped)

        # A stale costume selection or palette color is rejected, not rebound.
        for invalid, message in ((ActorPaletteStep(actor.id, 255, 17), "ungenutzt"),
                                 (ActorPaletteStep(actor.id, local, 254), "nicht vorhanden"),
                                 (ActorPaletteStep("Nonexistent", local, 17), "Actor")):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, message):
                canonical_json(replace(project, interaction_sequences=(replace(authored, steps=(invalid,)),)))
