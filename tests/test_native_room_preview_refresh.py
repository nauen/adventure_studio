"""Room changes accept a transient old hotspot only in read-only previews."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project


PREVIEWS = {"native_connection_fields": (None,), "native_position_form": (None,),
            "native_arrival_view": (), "native_hotspot_view": (), "native_object_mask_load": (1, 1)}
SAVES = {"native_connection_author", "native_exit_author", "native_hotspot_position_save",
         "native_object_mask_apply"}


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class RoomPreviewRefreshContract(unittest.TestCase):
    def test_only_read_only_automatic_refresh_bypasses_dropdown_preprocessing(self):
        from adventure_studio.studio_gradio import make_app
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = make_app().fns.values()
        found = set()
        blocked = set()
        for binding in callbacks:
            name = getattr(binding.fn, "__name__", "")
            if name in SAVES:
                self.assertTrue(binding.preprocess, name)
            if name not in PREVIEWS or not any(event == "change" for _, event in binding.targets):
                continue
            found.add(name)
            binding.fn(raw, "Service", "Tool", *PREVIEWS[name])
            if binding.preprocess:
                blocked.add(name)
        self.assertEqual(found, PREVIEWS.keys())
        self.assertFalse(blocked, f"Automatic read-only refreshes rejected before handling stays: {blocked}")

    def test_explicit_native_position_load_and_save_reject_a_stale_room_object(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app
        from adventure_studio.scumm_project import parse_document
        with tempfile.TemporaryDirectory() as work:
            story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        callbacks = make_app().fns.values()
        by_name = {getattr(binding.fn, "__name__", ""): binding.fn for binding in callbacks if binding.fn}
        load = by_name["native_position_load"]
        refresh = by_name["native_position_form"]
        save = by_name["native_hotspot_position_save"]
        loaded = load(raw, "Service", "StatusPanel")
        x, y = loaded[:2]
        self.assertEqual(loaded[-1], f"Entwurf geladen – Service / StatusPanel: {x},{y}")
        self.assertEqual(refresh(raw, "Service", "StatusPanel", loaded[-2]),
                         (gr.skip(),) * len(loaded))
        with self.assertRaisesRegex(gr.Error, "abwarten"):
            save(raw, False, story, "Service", "StatusPanel", x+8, y, None)
        updated, _, _, note = save(raw, False, story, "Service", "StatusPanel", x+8, y, loaded[-2])
        self.assertEqual(note, "Hotspot StatusPanel für Service gespeichert")
        moved = next(h for r in parse_document(updated).rooms if r.name == "Service"
                     for h in r.hotspots if h.id == "StatusPanel")
        self.assertEqual((moved.x, moved.y), (x+8,y))
        self.assertEqual(refresh(updated, "Service", "StatusPanel", loaded[-2])[-1],
                         f"Service / StatusPanel: {x+8},{y}")
