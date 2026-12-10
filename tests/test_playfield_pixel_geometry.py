from unittest import TestCase

from adventure_studio.scumm_playfield_pixel import playfield_pixel_expression


class PlayfieldPixelGeometry(TestCase):
    def test_reads_visible_game_image_not_absolute_room_position(self):
        self.assertEqual(playfield_pixel_expression(319, 143), "getPixel(319,143)")
        self.assertEqual(playfield_pixel_expression(17, 83, (32, 96)), "getPixel(17,51)")

    def test_rejects_points_outside_active_image_before_export(self):
        for x, y in ((-1, 24), (320, 24), (12, 144), (12, -1), (12.5, 24), (True, 24)):
            with self.subTest(x=x, y=y), self.assertRaises(ValueError):
                playfield_pixel_expression(x, y)
        with self.assertRaises(ValueError):
            playfield_pixel_expression(17, 96, (32, 96))

    def test_authored_sample_uses_active_crop_and_is_not_resampled_on_escape(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_playfield_pixel import PLAYFIELD_PIXEL_VALUE
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        from adventure_studio.studio_sequences import (
            append_sequence_step, sequence_playfield_context, sequence_step_fields,
            set_sequence_playfield, set_sequence_skippable,
        )
        from station_live_state_notice_scenario import ROOM, PANEL, seed

        story, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", PLAYFIELD_PIXEL_VALUE,
                                   None, None, "var:LightMark", None, 17, 83)
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Spielvariable setzen",
                                   None, None, "var:SceneFinished", 1)
        key = f"{ROOM}|{PANEL}|Pull"
        raw = set_sequence_playfield(raw, key, 32, 96, sequence_playfield_context(raw, key))
        raw = set_sequence_skippable(raw, key, True)
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(sequence_step_fields(reopened, key, 1)[3:7], ("var:LightMark", None, 17, 83))
        document = parse_document(reopened)
        room = next(item for item in document.rooms if item.name == ROOM)
        emitted = inject_interaction_sequences(scummc_room_source(room), ROOM, document.interaction_sequences,
                                               document.actors, document.costumes, room,
                                               inventory_rooms=document.rooms)
        self.assertIn("getPixel(17,51);", emitted)
        self.assertEqual(emitted.count("getPixel(17,51);"), 1)
        self.assertLess(emitted.index("getPixel(17,51);"), emitted.index("override {", emitted.index("getPixel(17,51);")))
        with self.assertRaisesRegex(ValueError, "sichtbaren Spielfelds"):
            set_sequence_playfield(reopened, key, 32, 80, sequence_playfield_context(reopened, key))
