"""Existing routines can be coordinated without copying steps."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import DelayStep, RoomCueStep, canonical_json, parse_document, room_cue_layout
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import ROOM_CUE_START, ROOM_CUE_WAIT, ROOM_CUE_STOP, edit_room_cue_action, save_room_cue
from examples.build_station import EXAMPLE, author_project


class RoomCueCompositionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, base = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        base, cls.coordinator = save_room_cue(base, "Service", None, "Wartungsprüfung")
        base, cls.worker = save_room_cue(base, "Service", None, "Messung")
        base, cls.other = save_room_cue(base, "Airlock", None, "Andere Kammer")
        cls.base, cls.game = save_room_cue(base, "Airlock", None, "Spielleitung", scope="game")

    def actions(self, raw, owner, rows, room="Service"):
        for kind, target, amount in rows:
            raw = edit_room_cue_action(raw, room, owner, "steps", "append", kind=kind, target_id=target, amount=amount)
        return raw

    def test_start_bounded_wait_and_stop_emit_distinct_native_operations(self):
        raw = self.actions(self.base, self.worker, (("Warten", None, 2),))
        raw = self.actions(raw, self.coordinator,
                           ((ROOM_CUE_START, self.worker, None), (ROOM_CUE_WAIT, self.worker, 5),
                            (ROOM_CUE_STOP, self.worker, None)))
        doc = parse_document(raw)
        cue = next(c for c in doc.room_cues if c.id == self.coordinator)
        self.assertEqual(cue.steps, (RoomCueStep(self.worker, "start"), RoomCueStep(self.worker, "wait", 5),
                                     RoomCueStep(self.worker, "stop")))
        self.assertTrue(room_cue_layout(cue).waits_for_cue)
        room = next(r for r in doc.rooms if r.name == "Service")
        src = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertIn("local script ASRoomCue1();", src)
        self.assertIn("ASRoomCue1();", src)
        self.assertIn("int ASCueWaitLeft;", src)
        self.assertIn("ASCueWaitLeft = 5 * 60;", src)
        self.assertIn("while (ASCueWaitLeft > 0 && isScriptRunning(ASRoomCue1))", src)
        self.assertIn("stopScript(ASRoomCue1);", src)

    def test_rejects_direct_cycle_across_start_and_handoff_but_allows_delayed_chain(self):
        raw = self.actions(self.base, self.coordinator, ((ROOM_CUE_START, self.worker, None),))
        with self.assertRaisesRegex(ValueError, "Schleife"):
            save_room_cue(raw, "Service", self.worker, "Messung", handoff_to=self.coordinator)
        with self.assertRaisesRegex(ValueError, "Schleife"):
            self.actions(raw, self.worker, ((ROOM_CUE_START, self.coordinator, None),))
        delayed = self.actions(raw, self.worker, (("Warten", None, 2), (ROOM_CUE_START, self.coordinator, None)))
        self.assertIn(DelayStep(2), next(cue.steps for cue in parse_document(delayed).room_cues if cue.id == self.worker))

    def test_rejects_wrong_scope_self_and_cancellation_hook_then_allows_global_worker(self):
        for other in (self.other, self.coordinator):
            with self.assertRaisesRegex(ValueError, "erreichbaren|denselben Ablauf"):
                self.actions(self.base, self.coordinator, ((ROOM_CUE_START, other, None),))
        with self.assertRaisesRegex(ValueError, "nur im laufenden"):
            edit_room_cue_action(self.base, "Service", self.coordinator, "on_cancel", "append",
                                 kind=ROOM_CUE_STOP, target_id=self.worker)
        with self.assertRaisesRegex(ValueError, "erreichbaren"):
            self.actions(self.base, self.game, ((ROOM_CUE_START, self.worker, None),), room="Airlock")
        raw = self.actions(self.base, self.coordinator, ((ROOM_CUE_START, self.game, None),))
        self.assertEqual(parse_document(raw).room_cues[0].steps, (RoomCueStep(self.game, "start"),))

    def test_wait_uses_one_real_local_place_only_when_needed(self):
        question = self.actions(self.base, self.coordinator, ((ROOM_CUE_WAIT, self.worker, 5), (ROOM_CUE_WAIT, self.game, 6)))
        doc = parse_document(question)
        first = replace(doc.room_cues[0], repetitions=2)
        layout = room_cue_layout(first)
        self.assertEqual(layout.declarations("  "), "  int ASCueWaitLeft;\n")
        self.assertEqual(layout.repeat_address(), 0x4001)
        self.assertEqual(parse_document(canonical_json(doc)), doc)
