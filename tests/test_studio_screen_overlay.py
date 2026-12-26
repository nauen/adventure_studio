from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PIL import Image

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_screen_overlay import SCREEN_OVERLAY_KIND, import_screen_overlay, overlay_indices
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step


class StudioScreenOverlay(TestCase):
    def test_import_persist_and_change_coordinates_without_reselecting_png(self):
        with TemporaryDirectory() as work:
            png = Path(work) / "Messgerät.png"
            picture = Image.new("RGBA", (3, 1))
            picture.putdata([(222, 70, 80, 255), (0, 0, 0, 0), (20, 90, 120, 255)])
            picture.save(png)
            overlay = import_screen_overlay(png, 60, 44, 3)
        raw = canonical_json(GameDocument("ScreenSignal", (scrolling_fixture(), destination_fixture())))
        doc = parse_document(append_sequence_step(raw, "Harbor", "Door", "Push",
                                                 "Warten", None, None, None, 1))
        block, = doc.interaction_sequences
        doc = replace(doc, interaction_sequences=(replace(block, steps=(overlay,)),))
        saved = canonical_json(doc)
        data = json.loads(saved)["interaction_sequences"][0]["steps"][0]
        self.assertEqual(data["label"], "Messgerät.png")
        self.assertEqual(parse_document(saved), doc)
        room = doc.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             doc.interaction_sequences, doc.actors, doc.costumes,
                                             room, inventory_rooms=doc.rooms)
        self.assertIn(f"object {overlay.symbol}", source)
        self.assertIn("class ASOverlayUntouchable @32;", source)
        self.assertIn(f"enqueueObject({overlay.symbol},60,44,3,1,255,255,1);", source)
        self.assertIn("ASAnimationWaitLeft -= VAR_TIMER;", source)
        self.assertEqual(source.count("int ASAnimationWaitLeft;"), 1)
        edited = replace(overlay, x=124, seconds=7)
        self.assertEqual(edited.symbol, overlay.symbol)
        self.assertEqual(overlay_indices(edited, ((0, 0, 0), (222, 70, 80), (20, 90, 120))),
                         b"\x01\xff\x02")
        from adventure_studio.palette_animation import PaletteCycle
        palette = ((0, 0, 0), (222, 69, 80), (20, 90, 119), (222, 70, 80), (20, 90, 120))
        self.assertEqual(overlay_indices(edited, palette, (PaletteCycle("Water", 3, 4, 8),)),
                         b"\x01\xff\x02")

    def test_regular_step_editor_keeps_saved_art_when_only_duration_changes(self):
        raw = canonical_json(GameDocument("ScreenSignal", (scrolling_fixture(), destination_fixture())))
        with TemporaryDirectory() as work:
            png = Path(work) / "panel.png"
            Image.new("RGBA", (2, 1), (255, 0, 0, 255)).save(png)
            raw = append_sequence_step(raw, "Harbor", "Door", "Push", SCREEN_OVERLAY_KIND,
                                       None, None, None, 3, 60, 44, overlay_path=png)
        old = parse_document(raw).interaction_sequences[0].steps[0]
        updated = replace_sequence_step(raw, "Harbor|Door|Push", 0, SCREEN_OVERLAY_KIND,
                                        None, None, None, 5, 62, 44)
        self.assertEqual(parse_document(updated).interaction_sequences[0].steps[0],
                         replace(old, seconds=5, x=62))

    def test_cannot_send_a_line_wider_than_the_stock_decoder_buffer(self):
        with TemporaryDirectory() as work:
            png = Path(work) / "wide.png"
            Image.new("RGBA", (1025, 1), (255, 0, 0, 255)).save(png)
            with self.assertRaisesRegex(ValueError, "native v6"):
                import_screen_overlay(png, 0, 0, 3)
