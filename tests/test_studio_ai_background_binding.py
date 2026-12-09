"""Portable Phase-4 acceptance slice; no provider request or UI stub."""
from dataclasses import replace
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.story_ai import preview_ai_response
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_ai_background import (
    approve_background, background_review_images, propose_background_change, stage_background,
)
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from test_professor_ai_review_path import CHOICE, operations


class StudioAiBackgroundBindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.original = parse_document(cls.native)
        cls.office = next(room for room in cls.original.rooms if room.name == "Office")
        cls.first = stage_background(cls.native, "Office", "OfficeUpload", cls.png((25, 29, 68)))
        cls.second = stage_background(cls.native, "Office", "OfficeUpload", cls.png((72, 81, 102)))

    @classmethod
    def png(cls, color):
        room = cls.office
        colors = tuple(bytes(color) for color in room.palette)
        image = Image.frombytes("RGB", (room.geometry.room_width, room.geometry.room_height),
                                b"".join(colors[i] for i in room.pixels))
        image.paste(color, (16, 8, 48, 40))
        target = BytesIO()
        image.save(target, "PNG")
        return target.getvalue()

    def proposed(self, **attrs):
        body = json.loads(operations())
        body["operations"].append({"op": "put", "kind": "asset", "entity": {
            "id": "OfficeNight", "target_kind": "scene", "target_id": "Office",
            "asset_kind": "background", "source_id": self.first.source_id,
            "digest": self.first.digest, **attrs,
        }})
        return preview_ai_response(self.story, json.dumps(body))

    def test_review_images_show_exact_bound_pixels_and_are_not_a_write(self):
        from PIL import ImageChops

        before, after = background_review_images(self.native, self.first, self.first)
        self.assertEqual(before.mode, "RGB")
        self.assertEqual(before.size, after.size)
        self.assertEqual(ImageChops.difference(before, after).getbbox(), (16, 8, 48, 40))
        self.assertEqual(after.getpixel((16, 8)), (25, 29, 68))
        self.assertEqual(parse_document(self.native), self.original)
        with self.assertRaisesRegex(ValueError, "Bild"):
            background_review_images(self.native, self.first, self.second)

    def test_provider_sees_only_one_locally_checked_candidate_not_image_bytes(self):
        expected = {"target_id": "Office", "source_id": self.first.source_id,
                    "digest": self.first.digest}
        seen = []

        def generate(system, user):
            self.assertIn("available_background", system)
            payload = json.loads(user)
            self.assertEqual(set(payload), {"story", "request", "available_background"})
            self.assertEqual(payload["available_background"], expected)
            seen.append(payload["request"])
            body = json.loads(operations())
            body["operations"].append({"op": "put", "kind": "asset", "entity": {
                "id": "OfficeNight", "target_kind": "scene", "asset_kind": "background",
                **expected,
            }})
            return json.dumps(body)

        pending = propose_background_change(self.story, self.native, "Setze das bereitgestellte Bürobild ein.",
                                            self.first, generate)
        self.assertEqual(seen, ["Setze das bereitgestellte Bürobild ein."])
        self.assertEqual(pending.base_json, self.proposed().base_json)
        current_office = next(room for room in parse_document(self.native).rooms if room.name == "Office")
        self.assertEqual(current_office, self.office)
        self.assertFalse(parse_story_document(self.story).assets)
        with self.assertRaisesRegex(ValueError, "Bild"):
            propose_background_change(self.story, self.native, "Ändere das Bild.", self.first,
                                      lambda *_: operations())  # No explicit resource attachment.

    def test_approval_is_atomic_and_preserves_independent_native_edit(self):
        story_before = parse_story_document(self.story)
        self.assertNotIn(CHOICE, {row.id for row in story_before.dialogue_choices})
        current = json.loads(self.native)
        current["inventory_layout"] = [2, 2]
        story, native = approve_background(self.story, json.dumps(current), self.proposed(),
                                           self.first, self.first)
        reopened_story, reopened_native = parse_studio_project(canonical_studio_project(story, native))
        self.assertIn(CHOICE, {row.id for row in parse_story_document(reopened_story).dialogue_choices})
        self.assertFalse(parse_story_document(reopened_story).assets)
        after = parse_document(compose_story_project(reopened_story, reopened_native))
        office = next(room for room in after.rooms if room.name == "Office")
        self.assertEqual((office.palette, office.pixels), (self.first.after.palette, self.first.after.pixels))
        saved_room = next(room for room in parse_document(native).rooms if room.name == "Office")
        self.assertEqual(saved_room, self.first.after)
        self.assertEqual(saved_room.walkboxes, self.office.walkboxes)
        self.assertLess({hotspot.id for hotspot in self.office.hotspots},
                        {hotspot.id for hotspot in office.hotspots})
        self.assertEqual(after.inventory_layout, (2, 2))
        self.assertEqual(parse_document(self.native), self.original)

    def test_apply_after_an_independent_object_edit_keeps_cancel_target(self):
        from adventure_studio.scumm_room_object_start import STOP_ROOM_OBJECT_KIND

        pending = self.proposed()
        native = append_sequence_step(self.native, "Office", "Assistant", "Open", "Warten",
                                      None, None, None, 6)
        native = append_sequence_step(native, "Office", "Door", "Close", STOP_ROOM_OBJECT_KIND,
                                      None, None, "Assistant", None)
        before = parse_document(native)
        story, updated = approve_background(self.story, native, pending, self.first, self.first)
        story, updated = parse_studio_project(canonical_studio_project(story, updated))
        after = parse_document(compose_story_project(story, updated))
        for obj, verb in (("Assistant", "Open"), ("Door", "Close")):
            def select(document):
                return next(s for s in document.interaction_sequences
                            if (s.room, s.hotspot_id, s.verb) == ("Office", obj, verb))
            self.assertEqual(select(after), select(before))
        office = next(room for room in after.rooms if room.name == "Office")
        self.assertEqual(office.pixels, self.first.after.pixels)
        self.assertIn(CHOICE, {row.id for row in parse_story_document(story).dialogue_choices})

    def test_approval_preserves_measured_position_and_native_motion_added_after_review(self):
        from adventure_studio.scumm_assets import scummc_room_source
        from adventure_studio.scumm_bootstrap import inject_interaction_sequences
        from adventure_studio.scumm_project import ROOM_POSITION_VALUE_KIND, WALK_TO_SAVED_POSITION_KIND
        from adventure_studio.studio_sequences import set_sequence_skippable

        pending = self.proposed()
        location = ("Office", "Door", "Push")
        raw = self.native
        for axis in ("x", "y"):
            raw = append_sequence_step(raw, *location, ROOM_POSITION_VALUE_KIND,
                                       f"actor:{axis}:SpeakerAssistant", None, "var:Saved" + axis.upper(), None)
        raw = append_sequence_step(raw, *location, WALK_TO_SAVED_POSITION_KIND,
                                   "SpeakerAssistant", "var:SavedY", "var:SavedX", None)
        raw = append_sequence_step(raw, *location, "Auf Actor warten",
                                   "SpeakerAssistant", None, None, None)
        raw = set_sequence_skippable(raw, "|".join(location), True)

        before = parse_document(compose_story_project(self.story, raw))
        story, updated = approve_background(self.story, raw, pending, self.first, self.first)
        story, updated = parse_studio_project(canonical_studio_project(story, updated))
        after = parse_document(compose_story_project(story, updated))

        def sequence(document):
            return next(s for s in document.interaction_sequences
                        if (s.room, s.hotspot_id, s.verb) == location)

        self.assertEqual(sequence(before), sequence(after))
        self.assertIn(CHOICE, {row.id for row in parse_story_document(story).dialogue_choices})
        office = next(room for room in after.rooms if room.name == "Office")
        self.assertEqual(office.pixels, self.first.after.pixels)
        source = inject_interaction_sequences(scummc_room_source(office), office.name,
                                              after.interaction_sequences, after.actors, after.costumes,
                                              office, inventory_rooms=after.rooms)
        for part in source.split("} override {", 1):
            order = tuple(part.index(fragment) for fragment in
                          ("ASGameVar_SavedX = getObjectX(SpeakerAssistant);",
                           "ASGameVar_SavedY = getObjectY(SpeakerAssistant);",
                           "walkActorTo(SpeakerAssistant, ASGameVar_SavedX, ASGameVar_SavedY);",
                           "waitForActor(SpeakerAssistant);"))
            self.assertEqual(tuple(sorted(order)), order)

    def test_rejects_wrong_hash_wrong_destination_and_same_name_reupload(self):
        for proposal, current in ((self.proposed(digest="a" * 64), self.first),
                                  (self.proposed(target_id="Archive"), self.first),
                                  (self.proposed(), self.second)):
            with self.subTest(current=current.digest):
                with self.assertRaisesRegex(ValueError, "Bild"):
                    approve_background(self.story, self.native, proposal, self.first, current)

    def test_rejects_changed_target_room_even_if_uploaded_bytes_still_match(self):
        current = json.loads(self.native)
        index = [row["name"] for row in current["rooms"]].index("Office")
        adapted = json.loads(self._other_native())
        current["rooms"][index] = adapted["rooms"][index]
        with self.assertRaisesRegex(ValueError, "raum.*geändert"):
            approve_background(self.story, json.dumps(current), self.proposed(), self.first, self.first)

    def _other_native(self):
        from adventure_studio.scumm_project import canonical_json

        return canonical_json(replace(self.original, rooms=tuple(
            self.second.after if room.name == "Office" else room for room in self.original.rooms)))
