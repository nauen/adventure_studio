"""Small regression for the real Gradio controls behind two movement branches."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (append_sequence_step, sequence_condition_fields,
                                                sequence_step_fields)


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class MovementVariantEditTest(unittest.TestCase):
    def test_named_variant_copy_and_selected_edit_keep_the_other_color(self):
        from adventure_studio.studio_gradio import make_app

        with tempfile.TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = {getattr(entry.fn, "__name__", ""): entry.fn
                     for entry in make_app().fns.values()}
        base = "Service|StatusPanel|Open"
        target = "native:actor-moving:SpeakerRobot"
        moving = f"{base}|{target}|1"
        standing = f"{base}|{target}|0"
        original_color, alternative_color = "#fa3060", "#30faf0"
        raw = append_sequence_step(original, "Service", "StatusPanel", "Open",
                                   "Raumfarbe setzen", None, None, None, 12, subtitle=original_color)
        starter = callbacks["native_condition_update"](raw, base, "Service", None, None)
        self.assertIn(("Wartungsroboter: in Bewegung", f"{target}:moving"), starter[0]["choices"])
        args = (0, "==", None, 0, "==", "and")
        saved = callbacks["native_condition_save_form"](
            raw, base, f"{target}:moving", None, starter[-2], "Service", *args)
        raw = next(iter(saved.values()))
        loaded = next(v for v in saved.values() if isinstance(v, tuple) and len(v) == 5 and v[0] == moving)
        duplicate = callbacks["native_duplicate_variant"](
            raw, moving, f"{target}:standing", None, loaded, "Service", *args)
        copied = next(iter(duplicate.values()))
        self.assertEqual(sequence_condition_fields(copied, moving), (target, 1))
        self.assertEqual(sequence_condition_fields(copied, standing), (target, 0))
        self.assertEqual(sequence_step_fields(copied, standing, 0)[-1], original_color)
        step = next(v for v in duplicate.values() if isinstance(v, tuple) and len(v) == 3 and v[:2] == (standing, 0))
        changed = callbacks["native_replace_step"](None, copied, standing, 0, step,
                    "Raumfarbe setzen", None, None, None, 12, 320, 100, "S", alternative_color)
        final = next(iter(changed.values()))
        self.assertEqual(sequence_step_fields(final, moving, 0)[-1], original_color)
        self.assertEqual(sequence_step_fields(final, standing, 0)[-1], alternative_color)
