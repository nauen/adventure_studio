"""Catches zero-based month and years-since-1900 in the exported clock action."""
import json
from unittest import TestCase

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import append_sequence_step


class NativeCalendarGameValue(TestCase):
    def _project(self, *parts):
        raw = canonical_json(GameDocument("Calendar", (scrolling_fixture(), destination_fixture())))
        doc = json.loads(append_sequence_step(raw, "Harbor", "Door", "Push",
                                              "Warten", None, None, None, 1))
        doc["interaction_sequences"][0]["steps"] = [
            {"type": "sample_calendar_value", "name": f"Clock_{part}", "part": part}
            for part in parts
        ]
        return doc

    def test_calendar_values_have_author_facing_units_in_v6(self):
        names = {"year": "VAR_TIMEDATE_YEAR + 1900", "month": "VAR_TIMEDATE_MONTH + 1",
                 "day": "VAR_TIMEDATE_DAY", "hour": "VAR_TIMEDATE_HOUR", "minute": "VAR_TIMEDATE_MINUTE"}
        doc = self._project(*names)
        model = parse_document(json.dumps(doc))
        self.assertEqual(model, parse_document(canonical_json(model)))
        room = model.rooms[0]
        source = inject_interaction_sequences(scummc_room_source(room), room.name,
                                             model.interaction_sequences, model.actors, model.costumes,
                                             room, inventory_rooms=model.rooms)
        for part, expression in names.items():
            self.assertRegex(source, rf"getDateTime\(\);\s+ASGameVar_Clock_{part}\s*=\s+{expression.replace('+', '[+]')};")
        self.assertNotIn("VAR_TIMEDATE_SECOND", source)


    def test_v6_cannot_read_seconds_or_unknown_clock_parts(self):
        for part in ("second", "unknown"):
            with self.subTest(part=part):
                with self.assertRaisesRegex(ValueError, "Jahr, Monat, Tag, Stunde oder Minute"):
                    parse_document(json.dumps(self._project(part)))
