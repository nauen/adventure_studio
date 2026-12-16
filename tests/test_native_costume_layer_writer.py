"""New costume authoring must preserve two independent native limb sequences."""
from dataclasses import replace
import unittest

from adventure_studio.scumm_costume import CostumeAsset, CostumeAnimation, CostumeDirection, CostumeFrame, costume_source


def primitive_costume():
    colors = ((0, 0, 0), (240, 150, 80), (20, 200, 230)) + ((0, 0, 0),) * 29
    frames = (CostumeFrame("Body", 8, 8, bytes([1]) * 64, -4, -4),
              CostumeFrame("Fist", 3, 5, bytes([2]) * 15, -1, -3),
              CostumeFrame("Signal", 5, 5, bytes([2, 0, 0, 0, 0] * 5), -2, -3))
    return CostumeAsset("Pilot", ((0, 0, 0),) * 16 + colors, frames, (
        CostumeAnimation("walk", (CostumeDirection("S", ("Body",)),), index=8),
        CostumeAnimation("gesture", (CostumeDirection("S", ("Body",), False),), index=24),
    ))


class NativeCostumeLayerWriterTest(unittest.TestCase):
    def test_scummc_writer_respects_order_and_independent_layer_commands(self):
        from adventure_studio.scumm_costume import CostumeLayerTrack

        before = primitive_costume()
        walk, gesture = before.animations
        body, = walk.directions
        overlay = CostumeLayerTrack("signalArm", ("Fist", "Signal"), False)
        start = replace(walk, directions=(replace(body, layers=(overlay,)),))
        hide = replace(gesture, directions=(replace(gesture.directions[0], commands=(),
                       layers=(CostumeLayerTrack("signalArm", ("HIDE",), False),)),))
        with_layers = replace(before, layer_order=("signalArm", "body"), animations=(start, hide))
        source = costume_source(with_layers)
        self.assertIn("limb signalArm;\nlimb body;", source)
        self.assertIn("S = { body(Body), signalArm(Fist, Signal) !LOOP };", source)
        self.assertIn("S = { signalArm(HIDE) !LOOP };", source)
        self.assertIn("S = { body(Body) };", costume_source(before))

    def test_project_roundtrip_preserves_layer_order_and_untouched_body(self):
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.scumm_costume import CostumeLayerTrack

        before = primitive_costume()
        first, gesture = before.animations
        variant = replace(gesture, directions=(CostumeDirection("S", (), layers=(
            CostumeLayerTrack("signalArm", ("Signal",), False),
        )),))
        authored = replace(before, layer_order=("signalArm", "body"), animations=(first, variant))
        doc = GameDocument("layered", (scrolling_fixture(), destination_fixture()), costumes=(authored,))
        self.assertEqual(parse_document(canonical_json(doc)), doc)
        legacy = canonical_json(replace(doc, costumes=(before,)))
        self.assertNotIn('"layer_order"', legacy)
        self.assertNotIn('"layers"', legacy)
        with self.assertRaisesRegex(ValueError, "declared"):
            canonical_json(replace(doc, costumes=(replace(authored, layer_order=("body",)),)))

    def test_add_and_save_an_independent_layer_using_authoring_operations(self):
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.studio_actors import add_costume_layer, set_costume_animation

        before = primitive_costume()
        doc = GameDocument("layered", (scrolling_fixture(), destination_fixture()), costumes=(before,))
        with_layer = add_costume_layer(canonical_json(doc), "Pilot", "SignalArm", "body")
        track = set_costume_animation(with_layer, "Pilot", "walk", 8, "S", "Fist,Signal", False, "SignalArm")
        updated = parse_document(track).costumes[0]
        self.assertEqual(updated.layer_order, ("SignalArm", "body"))
        direction, = updated.animations[0].directions
        self.assertEqual(direction.commands, ("Body",))
        self.assertEqual(direction.layers[0].commands, ("Fist", "Signal"))
        self.assertFalse(direction.layers[0].loop)
        cleared = parse_document(set_costume_animation(track, "Pilot", "gesture", 24,
                                                       "S", "", False, "SignalArm")).costumes[0]
        self.assertIn("S = { body(Body) !LOOP, SignalArm() !LOOP };", costume_source(cleared))
        self.assertEqual(cleared.animations[0], updated.animations[0])


    def test_editing_existing_body_animation_preserves_the_overlay(self):
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.scumm_costume import CostumeLayerTrack
        from adventure_studio.studio_actors import set_costume_animation

        before = primitive_costume()
        walk, gesture = before.animations
        body, = walk.directions
        overlay = CostumeLayerTrack("signalArm", ("Signal",), False)
        start = replace(walk, directions=(replace(body, layers=(overlay,)),))
        authored = replace(before, layer_order=("signalArm", "body"), animations=(start, gesture))
        doc = GameDocument("layered", (scrolling_fixture(), destination_fixture()), costumes=(authored,))
        updated = parse_document(set_costume_animation(canonical_json(doc), "Pilot", "walk", 8,
                                                       "S", "Fist,Body", False))
        changed, = updated.costumes[0].animations[0].directions
        self.assertEqual(changed.commands, ("Fist", "Body"))
        self.assertEqual(changed.layers, (overlay,))



    def test_overlay_timeline_can_reorder_and_clear_only_its_own_frames(self):
        from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
        from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
        from adventure_studio.studio_actors import (
            add_costume_layer, costume_animation_steps, costume_timeline_images, edit_costume_timeline,
            set_costume_animation,
        )

        doc = GameDocument("layered", (scrolling_fixture(), destination_fixture()), costumes=(primitive_costume(),))
        raw = add_costume_layer(canonical_json(doc), "Pilot", "SignalArm", "body")
        raw = set_costume_animation(raw, "Pilot", "walk", 8, "S", "Fist,Signal", False, "SignalArm")
        with self.assertRaisesRegex(ValueError, "mindestens einen Animationsschritt"):
            edit_costume_timeline(raw, "Pilot", "walk", "S", 0, "Entfernen")

        self.assertEqual(costume_animation_steps(raw, "Pilot", "walk", "S", "SignalArm"), ("Fist", "Signal"))
        self.assertEqual(tuple(label for _, label in costume_timeline_images(raw, "Pilot", "walk", "S", "SignalArm")),
                         ("1. Fist", "2. Signal"))
        raw = edit_costume_timeline(raw, "Pilot", "walk", "S", 0, "Nach unten", layer="SignalArm")
        self.assertEqual(costume_animation_steps(raw, "Pilot", "walk", "S", "SignalArm"), ("Signal", "Fist"))
        raw = edit_costume_timeline(raw, "Pilot", "walk", "S", 0, "Entfernen", layer="SignalArm")
        raw = edit_costume_timeline(raw, "Pilot", "walk", "S", 0, "Entfernen", layer="SignalArm")
        direction, = parse_document(raw).costumes[0].animations[0].directions
        self.assertEqual(direction.commands, ("Body",))
        self.assertEqual(direction.layers[0].commands, ())
        self.assertIn("SignalArm() !LOOP", costume_source(parse_document(raw).costumes[0]))
