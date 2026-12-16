"""Existing source-window shadows must survive loading a normal step for editing."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_room_shadow import ROOM_SHADOW_KIND, RoomShadowStep
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_selected_sequence_step, append_sequence_step, replace_sequence_step, sequence_step_fields,
)
from station_live_state_notice_scenario import PANEL, ROOM, seed


class RoomShadowSourcePreservationTest(TestCase):
    def test_replacing_same_form_fields_preserves_existing_source_range(self):
        story, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ROOM_SHADOW_KIND,
                                   None, None, None, None, 0, 16, "S", "128, 128, 128")
        doc = parse_document(raw)
        sequence = next(s for s in doc.interaction_sequences if
                        (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Open"))
        # File produced by an already supported model (not a workaround for authoring).
        index = len(sequence.steps) - 1
        original = RoomShadowStep(128, 128, 128, 0, 16, (5, 5))
        fixtures = tuple(replace(s, steps=(*s.steps[:index], original)) if s == sequence else s
                         for s in doc.interaction_sequences)
        raw = canonical_json(replace(doc, interaction_sequences=fixtures))
        _, opened = parse_studio_project(canonical_studio_project(story, raw))
        identity = f"{ROOM}|{PANEL}|Open"
        form = sequence_step_fields(opened, identity, index)
        self.assertEqual(form[9:11], ("5", "5"))
        changed = replace_sequence_step(opened, identity, index, *form[:9])
        doc = parse_document(changed)
        actual = next(s.steps[index] for s in doc.interaction_sequences if
                      (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Open"))
        self.assertEqual(actual, original)
        self.assertIn("shiftShadowPalette(0,16,128,128,128,5,6)", actual.scummc())
        reset = replace_sequence_step(changed, identity, index, *form[:9], shadow_source=None)
        self.assertEqual(sequence_step_fields(reset, identity, index)[9:11], ("", ""))

    def test_normal_form_distinguishes_all_single_and_invalid_range(self):
        from adventure_studio.scumm_room_shadow import shadow_source_from_fields
        self.assertIsNone(shadow_source_from_fields("", " "))
        self.assertEqual(shadow_source_from_fields(" 255 ", "255"), (255, 255))
        self.assertEqual(shadow_source_from_fields("0", "16"), (0, 16))
        for first, last in (("4", ""), ("", "0"), ("-1", "3"), ("2.5", "3"), ("7", "4"), ("0", "256")):
            with self.subTest(first=first, last=last), self.assertRaises(ValueError):
                shadow_source_from_fields(first, last)

    def test_both_normal_add_paths_keep_the_explicit_source(self):
        story, raw = seed()
        identity = f"{ROOM}|{PANEL}|Open"
        args = (ROOM_SHADOW_KIND, None, None, None, None, 0, 16, "S", "128, 128, 128")
        appended = append_sequence_step(raw, ROOM, PANEL, "Open", *args, shadow_source=(0, 0))
        selected = append_selected_sequence_step(raw, identity, *args, shadow_source=(0, 0))
        self.assertEqual(appended, selected)
        _, reopened = parse_studio_project(canonical_studio_project(story, selected))
        self.assertEqual(appended, reopened)
        step = next(s.steps[-1] for s in parse_document(reopened).interaction_sequences
                    if (s.room, s.hotspot_id, s.verb) == (ROOM, PANEL, "Open"))
        self.assertEqual(step.source_window, (0, 0))
