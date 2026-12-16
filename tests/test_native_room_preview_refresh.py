"""Room changes accept a transient old hotspot only in read-only previews."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project


PREVIEWS = {"native_connection_fields": (None,), "native_exit_fields": (None,),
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
