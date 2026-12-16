"""R14: author native shake cues and preserve the final state on Escape."""
import json
import unittest

from adventure_studio.scumm_assets import destination_fixture, scummc_room_source, scrolling_fixture
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import GameDocument, canonical_json, parse_document
from adventure_studio.studio_sequences import (
    append_sequence_step, sequence_step_fields, sequence_steps, set_sequence_skippable,
)


class RoomShakeTests(unittest.TestCase):
    def setUp(self):
        self.raw = canonical_json(GameDocument("RoomShake", (scrolling_fixture(), destination_fixture())))
        self.identity = "Harbor|Key|Close"

    def author(self, *labels):
        raw = self.raw
        for label in labels:
            raw = append_sequence_step(raw, "Harbor", "Key", "Close", label,
                                       None, None, None, 2)
        return raw

    def test_on_off_roundtrip_and_skip_final_state(self):
        labels = ("Bildschirmwackeln starten", "Warten", "Bildschirmwackeln stoppen")
        raw = set_sequence_skippable(self.author(*labels), self.identity, True)
        reopened = parse_document(raw)
        saved = canonical_json(reopened)
        self.assertEqual(raw, saved)
        self.assertEqual(tuple(sequence_step_fields(saved, self.identity, i)[0] for i in range(3)), labels)
        self.assertIn(labels[2], sequence_steps(saved, self.identity)[2])
        room = reopened.rooms[0]
        normal, skip = inject_interaction_sequences(
            scummc_room_source(room), room.name, reopened.interaction_sequences, (), (), room,
        ).split("} override {", 1)
        self.assertLess(normal.index("setShakeOn();"), normal.index("delaySeconds(2);"))
        self.assertLess(normal.index("delaySeconds(2);"), normal.index("setShakeOff();"))
        self.assertNotIn("setShakeOn();", skip)
        self.assertNotIn("delaySeconds(", skip)
        self.assertEqual(skip.count("setShakeOff();"), 1)

    def test_untouched_sequences_do_not_emit_shake_and_final_on_is_intentional(self):
        for labels, expected in ((("Warten",), None),
                                 (("Bildschirmwackeln stoppen", "Bildschirmwackeln starten"), "On")):
            with self.subTest(labels=labels):
                document = parse_document(set_sequence_skippable(self.author(*labels), self.identity, True))
                room = document.rooms[0]
                emitted = inject_interaction_sequences(
                    scummc_room_source(room), room.name, document.interaction_sequences, (), (), room,
                )
                if expected is None:
                    self.assertIn("try {", emitted)
                    self.assertNotIn("} override {", emitted)
                    self.assertNotIn("setShake", emitted)
                else:
                    _, skip = emitted.split("} override {", 1)
                    self.assertEqual(skip.count("setShakeOn();"), 1)
                    self.assertNotIn("setShakeOff();", skip)

    def test_invalid_operation_cannot_be_loaded(self):
        raw = self.author("Bildschirmwackeln starten")
        data = json.loads(raw)
        data["interaction_sequences"][0]["steps"][0]["operation"] = "reset"
        with self.assertRaisesRegex(ValueError, "shake operation"):
            parse_document(json.dumps(data))
