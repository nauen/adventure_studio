"""Room changes accept a transient old hotspot only in read-only previews."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project


PREVIEWS = {"native_connection_fields": (None,), "native_exit_fields": (),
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

    def test_repeated_refresh_keeps_the_unsaved_connection_selection(self):
        import gradio as gr
        from adventure_studio.scumm_project import parse_document
        from adventure_studio.studio_gradio import make_app
        with tempfile.TemporaryDirectory() as work:
            _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        document = parse_document(raw)
        room = next(r for r in document.rooms if r.hotspots)
        hotspot = room.hotspots[0]
        other_room = next(r for r in document.rooms if r.name != room.name)
        refresh = next(binding.fn for binding in make_app().fns.values()
                       if getattr(binding.fn, "__name__", "") == "native_connection_fields")
        _, selected = refresh(raw, room.name, hotspot.id, None)
        self.assertEqual(refresh(raw, room.name, hotspot.id, selected), (gr.skip(), gr.skip()))
        update, changed = refresh(raw, other_room.name, hotspot.id, selected)
        self.assertNotEqual(update, gr.skip())
        self.assertEqual(changed[0], other_room.name)
        self.assertNotIn(other_room.name, update["choices"])
        self.assertIn(room.name, update["choices"])
