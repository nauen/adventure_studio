"""Lossless grouping for ordinary COST files; no legacy project migration."""
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from adventure_studio.scumm_costume import costume_source
from adventure_studio.scumm_costume_recovery import recover_costume
from adventure_studio.scumm_costume_tracks import costume_animation_slots, read_costume_tracks
from adventure_studio.scumm_costume_view import read_costume_palette
from test_scumm_costume_tracks import PILOT
from test_scumm_costume_view import PALS
from test_native_costume_layer_writer import primitive_costume


class CostumeGroupTest(TestCase):
    def test_scummc_writer_accepts_group_not_divisible_by_four(self):
        cost = primitive_costume()
        walk, gesture = cost.animations
        variant = replace(cost, animations=(replace(walk, index=2), replace(gesture, index=11)))
        script = costume_source(variant)
        self.assertIn("anim walk @ 2", script)
        self.assertIn("anim gesture @ 11", script)
        self.assertIn("anim walk @ 8", costume_source(cost))

    def test_reserved_runtime_number_does_not_become_a_usable_group(self):
        cost = primitive_costume()
        with self.assertRaisesRegex(ValueError, "supported range"):
            costume_source(replace(cost, animations=(replace(cost.animations[0], index=62),)))
        with patch("adventure_studio.scumm_costume_recovery.costume_animation_slots",
                   return_value=(62 * 4 + 2,)), patch(
            "adventure_studio.scumm_costume_recovery.read_costume_tracks",
            return_value=read_costume_tracks(PILOT, 34),
        ):
            with self.assertRaisesRegex(ValueError, "reserviert"):
                recover_costume(PILOT, read_costume_palette(PALS), "Reserved")

    def test_recovered_native_groups_keep_directions_and_do_not_rename_legacy(self):
        original = costume_animation_slots(PILOT)
        changes = {slot: (slot // 4 if slot // 4 != 8 else 2) * 4 + slot % 4 for slot in original}
        # Only the slot list is substituted here; dimensions, pixels and tracks
        # are decoded from the real COST fixture. CI separately compiles group 2.
        inverse = {new: old for old, new in changes.items()}
        with patch("adventure_studio.scumm_costume_recovery.costume_animation_slots",
                   return_value=tuple(sorted(inverse))), patch(
            "adventure_studio.scumm_costume_recovery.read_costume_tracks",
            side_effect=lambda data, slot: read_costume_tracks(data, inverse[slot]),
        ):
            classic = recover_costume(PILOT, read_costume_palette(PALS), "Classic")
        walk = next(anim for anim in classic.animations if anim.name == "walk")
        self.assertEqual(walk.index, 2)
        self.assertEqual(tuple(d.direction for d in walk.directions), ("W", "E", "S", "N"))
        prior = recover_costume(PILOT, read_costume_palette(PALS), "Legacy")
        self.assertEqual(next(anim for anim in prior.animations if anim.name == "walk").index, 8)
