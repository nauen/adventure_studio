"""Exercise the actual Studio callbacks with a local, deterministic provider."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import ImageChops

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from test_professor_ai_review_path import CHOICE, NODE, REVIEWED_TEXT, operations
import test_studio_ai_background_binding as background_fixture


@unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
class BackgroundReviewControlsTest(unittest.TestCase):
    def test_preview_edit_and_atomic_approval_recheck_the_current_upload(self):
        import gradio as gr
        from adventure_studio.studio_gradio import make_app

        Fixture = background_fixture.StudioAiBackgroundBindingTest
        Fixture.setUpClass()
        story, native = Fixture.story, Fixture.native
        app = make_app()

        def handler(name):
            function, = [f.fn for f in app.fns.values() if getattr(f.fn, "__name__", "") == name]
            return function

        refreshed = handler("background_rooms")(native, None)
        self.assertIn("Office", refreshed["choices"])
        self.assertNotIn("value", refreshed)  # Delayed empty-state refresh is never a reset.
        self.assertNotIn("value", handler("background_rooms")(native, "Office"))
        self.assertIsNone(handler("background_rooms")(native, "DeletedRoom")["value"])
        calls = []

        def fake_provider(system, payload):
            request = json.loads(payload)
            self.assertEqual(set(request), {"story", "request", "available_background"})
            candidate = request["available_background"]
            self.assertEqual(candidate["target_id"], "Office")
            self.assertNotIn(".png", payload)
            calls.append(candidate)
            result = json.loads(operations())
            result["operations"].append({"op": "put", "kind": "asset", "entity": {
                "id": "OfficeNight", "target_kind": "scene", "asset_kind": "background", **candidate,
            }})
            return json.dumps(result)

        with TemporaryDirectory() as work:
            upload = Path(work) / "Office.png"
            first_bytes = Fixture.png((25, 29, 68))
            upload.write_bytes(first_bytes)
            with patch("adventure_studio.ai_provider.generate_openai_operations", fake_provider):
                proposal, report = handler("propose_ai")(
                    story, "Nutze das Bürobild und ergänze den Dialog.", native, True, "Office", str(upload))
            self.assertNotIn(CHOICE, story)
            self.assertEqual(len(calls), 1)
            self.assertIsNotNone(proposal, report)
            self.assertIn("Wie komme ich ins Labor?", report)
            self.assertNotIn("asset references", report)
            visible, status, before, after = handler("background_images")(
                story, proposal, native, True, "Office", str(upload))
            self.assertTrue(visible["visible"])
            self.assertIn("Vorschau", status)
            self.assertEqual(ImageChops.difference(before, after).getbbox(), (16, 8, 48, 40))

            revised, report = handler("review_revision")(
                story, proposal, NODE, REVIEWED_TEXT, native, True, "Office", str(upload))
            self.assertIn(REVIEWED_TEXT, report)
            upload.write_bytes(Fixture.png((72, 81, 102)))  # Same name, different content
            _, status, before, after = handler("background_images")(
                story, revised, native, True, "Office", str(upload))
            self.assertIn("nicht mehr gültig", status)
            self.assertIsNone(before)
            self.assertIsNone(after)
            with self.assertRaisesRegex(gr.Error, "Bild"):
                handler("confirm")(story, revised, native, True, "Office", str(upload))

            upload.write_bytes(first_bytes)
            other_edit = json.loads(native)
            other_edit["inventory_layout"] = [2, 2]
            from adventure_studio.music_demo import original_midi_theme
            from adventure_studio.studio_sequences import append_sequence_step
            midi = Path(work) / "office-signal.mid"
            midi.write_bytes(original_midi_theme())
            edited_native, *_ = handler("native_music_import_layer")(json.dumps(other_edit), "Office",
                                                                     "PendingOfficeSignal", str(midi))
            edited_native, *_ = handler("native_music_import_layer")(edited_native, "Office",
                                                                     "PendingOfficeLayer", str(midi))
            for kind, beat in (("Musik starten", None), ("Auf Musikschlag warten", 7), ("Musik stoppen", None)):
                edited_native = append_sequence_step(edited_native, "Office", "Assistant", "Open", kind,
                                                     None, None, "PendingOfficeSignal", beat)
            from adventure_studio.scumm_music_queue import CLEAR_MUSIC_QUEUE_KIND, QUEUE_MUSIC_KIND, ClearMusicQueueStep
            edited_native = append_sequence_step(edited_native, "Office", "Assistant", "Close",
                                                 QUEUE_MUSIC_KIND, "PendingOfficeSignal", None,
                                                 "PendingOfficeLayer", 7)
            edited_native = append_sequence_step(edited_native, "Office", "Assistant", "Close",
                                                 CLEAR_MUSIC_QUEUE_KIND, None, None, None, None)
            updated_story, updated_native, cleared, *_ = handler("confirm")(
                story, revised, edited_native, True, "Office", str(upload))
            self.assertIsNone(cleared)
            uploaded_file_digest = calls[0]["digest"]
            self.assertNotIn(uploaded_file_digest, updated_story)
            self.assertIn(REVIEWED_TEXT, updated_story)
            saved = canonical_studio_project(updated_story, updated_native)
            self.assertNotIn(str(upload), saved)
            reopened_story, reopened_native = parse_studio_project(saved)
            self.assertIn(CHOICE, reopened_story)
            document = parse_document(reopened_native)
            self.assertEqual(document.inventory_layout, (2, 2))
            reopened_office = next(room for room in document.rooms if room.name == "Office")
            original_office = next(room for room in parse_document(native).rooms if room.name == "Office")
            self.assertEqual(reopened_office.music_id, original_office.music_id)
            signal, = [a for a in document.music_assets if a.id == "PendingOfficeSignal"]
            self.assertEqual(signal.midi, original_midi_theme())
            sequence, = [s for s in document.interaction_sequences if
                         (s.room, s.hotspot_id, s.verb) == ("Office", "Assistant", "Open")]
            self.assertEqual([(s.operation, s.music_id) for s in sequence.steps],
                             [("start", "PendingOfficeSignal"), ("wait", "PendingOfficeSignal"),
                              ("stop", "PendingOfficeSignal")])
            self.assertEqual(sequence.steps[1].beat, 7)
            from adventure_studio.scumm_project import export_document
            from adventure_studio.studio_midi_tracks import read_midi
            scheduled, = [s for s in document.interaction_sequences if
                          (s.room, s.hotspot_id, s.verb) == ("Office", "Assistant", "Close")]
            trigger, cancel = scheduled.steps
            self.assertIsInstance(cancel, ClearMusicQueueStep)
            self.assertEqual((trigger.source, trigger.music_id, trigger.beat),
                             ("PendingOfficeSignal", "PendingOfficeLayer", 7))
            export = Path(work) / "export"
            export_document(document, export)
            inserted = read_midi((export / "PendingOfficeSignal.mid").read_bytes())
            source = read_midi(signal.midi)
            event, = [e for track in inserted.tracks for e in track.events if e.message.startswith(b"\xf0\x05\x7d\x40")]
            self.assertEqual(event.tick, 6 * source.division)
            self.assertEqual((export / "PendingOfficeLayer.mid").read_bytes(), original_midi_theme())
            from adventure_studio.scumm_bootstrap import inject_interaction_sequences
            code = inject_interaction_sequences((export / "Office.scc").read_text(),
                                                "Office", document.interaction_sequences,
                                                document.actors, document.costumes, reopened_office,
                                                inventory_rooms=document.rooms, music_assets=document.music_assets)
            scene = code.split("case Close:", 1)[1]
            self.assertLess(scene.index("imQueueTrigger("), scene.index("imClearQueue();"))
            self.assertEqual((reopened_office.palette, reopened_office.pixels, reopened_office.walkboxes),
                             (Fixture.first.after.palette, Fixture.first.after.pixels, Fixture.office.walkboxes))
