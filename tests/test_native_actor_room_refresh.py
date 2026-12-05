"""Autosync reads tolerate the earlier actor while the author changes rooms."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class ActorRoomRefreshTest(unittest.TestCase):
    def test_room_refresh_coalesces_passive_reads_but_keeps_writes_preprocessed(self):
        from adventure_studio.studio_gradio import make_app

        bindings = tuple(make_app().fns.values())

        def named(name):
            return [binding for binding in bindings if getattr(binding.fn, "__name__", "") == name]

        for name in ("actor_palette_hint", "native_actor_zclip_update",
                     "movement_preview_fields", "transfer_plane_fields", "native_actor_update"):
            with self.subTest(name=name):
                binding, = named(name)
                self.assertFalse(binding.preprocess)
                self.assertEqual(binding.trigger_mode, "always_last")
        pick, = named("transfer_plane_pick")
        self.assertTrue(pick.preprocess)
