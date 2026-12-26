"""Lighthouse feedback remains in the editable project and native story export."""
from dataclasses import replace
import unittest

from examples.build_lighthouse_chapter import chapter_story
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_speech_placement import SpeechPlacement
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, author_object_feedback, author_story_subtitles


class LighthouseChapterTextTest(unittest.TestCase):
    def test_story_inspection_and_pickup_share_the_fixed_safe_screen_area(self):
        story = chapter_story()
        native = parse_document(compose_story_project(story))
        old = native.rooms[0]
        self.assertIn("egoSay(", scummc_room_source(old))
        room = replace(old, story_subtitles=SpeechPlacement(160,18,"center",304),
                       hotspots=tuple(replace(h, pickup_text="Tobias' Zettel.")
                                      if h.id=="HarborNote" else h for h in old.hotspots))
        raw = canonical_json(replace(native, rooms=(room,*native.rooms[1:])))
        _, restored = parse_studio_project(canonical_studio_project(story,raw))
        result = parse_document(restored).rooms[0]
        self.assertEqual(result.story_subtitles, room.story_subtitles)
        source = scummc_room_source(result)
        note = source.split("object HarborNote {",1)[1]
        self.assertIn("actorPrintAt(160,18);", note)
        self.assertIn("actorPrintClipped(304);", note)
        acquire = note.split("case PickUp:",1)[1].split("return;",1)[0]
        self.assertLess(acquire.index("pickupObject"), acquire.index('actorPrint("Tobias'))


    def test_authoring_feedback_updates_only_selected_room_and_object(self):
        story = chapter_story()
        base = compose_story_project(story)
        placement = SpeechPlacement(160,20,"center",304)
        raw = author_story_subtitles(base, "Workshop", placement)
        raw = author_object_feedback(raw, "Workshop", "BrokenFuse",
                                     "Die Sicherung ist durch.", "Ich brauche Kupferdraht.")
        _, restored = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(restored, raw)
        room = next(r for r in parse_document(restored).rooms if r.name == "Workshop")
        self.assertEqual(room.story_subtitles, placement)
        source = scummc_room_source(room)
        self.assertIn("actorPrintAt(160,20);", source)
        self.assertIn('Ich brauche Kupferdraht.', source)
        with self.assertRaises(ValueError):
            author_object_feedback(raw, "Workshop", "DoorLocalRestorePower", "Aufheben.", None)
        with self.assertRaises(ValueError):
            author_story_subtitles(raw, "Workshop", SpeechPlacement(320,20,"center"))
        cleared = author_object_feedback(raw, "Workshop", "BrokenFuse", None, None)
        cleared = author_story_subtitles(cleared, "Workshop", None)
        self.assertEqual(cleared, base)

    def test_unmatched_use_on_card_without_a_positive_use_rule(self):
        story = chapter_story()
        base = compose_story_project(story)
        raw = author_object_feedback(base, "Workshop", "MaintenanceCard", None,
                                     "Damit kann ich die Dienstkarte nicht lesen.")
        raw = author_story_subtitles(raw, "Workshop", SpeechPlacement(160,20,"center",304))
        _, restored = parse_studio_project(canonical_studio_project(story, raw))
        room = next(r for r in parse_document(restored).rooms if r.name == "Workshop")
        self.assertFalse(any(rule.target_id == "MaintenanceCard" for rule in room.use_rules))
        source = scummc_room_source(room)
        marker = "    object MaintenanceCard {"
        segment = source.split(marker,1)[1].split("    object ",1)[0]
        self.assertIn("case LookAt:", segment)
        self.assertEqual(segment.count("case Use:"),1)
        miss = segment.split("case Use:",1)[1].split("return;",1)[0]
        self.assertIn("actorPrintAt(160,20);", miss)
        self.assertIn("Damit kann ich die Dienstkarte nicht lesen.", miss)
        self.assertNotIn("setObject", miss)
        self.assertNotIn("pickupObject", miss)
        original = next(r for r in parse_document(base).rooms if r.name == "Workshop")
        original_segment = scummc_room_source(original).split(marker,1)[1].split("    object ",1)[0]
        self.assertNotIn("case Use:", original_segment)
