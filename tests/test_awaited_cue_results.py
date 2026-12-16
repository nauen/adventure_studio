"""A selected normal background start can wait and receive its own result."""
from dataclasses import replace
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_local_layout import CueLocalLayout
from adventure_studio.scumm_cue_result import awaited_slot_count
from adventure_studio.scumm_project import DelayStep, canonical_json, parse_document
from adventure_studio.studio_nested_cue_inputs import (
    nested_cue_input_selection, nested_cue_result_choices, save_nested_cue_input, save_nested_cue_result,
)
from adventure_studio.studio_sequences import ROOM_CUE_START, edit_room_cue_action, set_room_cue_result
from test_room_cue_composition import RoomCueCompositionTest as Fixture


class AwaitedCueResultsTest(TestCase):
    @classmethod
    def setUpClass(cls):
        Fixture.setUpClass()
        cls.room, cls.owner, cls.worker = "Service", Fixture.coordinator, Fixture.worker
        raw = edit_room_cue_action(Fixture.base, cls.room, cls.worker, "steps", "append",
                                   kind="Startwert in temporären Ablaufwert übernehmen",
                                   source="var:Messwert", target_id="Abgelesen")
        raw = edit_room_cue_action(raw, cls.room, cls.worker, "steps", "append", kind="Warten", amount=2)
        raw = edit_room_cue_action(raw, cls.room, cls.worker, "steps", "append",
                                   kind="Temporären Ablaufwert ändern", target_id="Abgelesen", amount=1)
        raw = set_room_cue_result(raw, cls.room, cls.worker, "local:Abgelesen")
        raw = edit_room_cue_action(raw, cls.room, cls.owner, "steps", "append",
                                   kind="Temporären Ablaufwert setzen", target_id="EigeneMessung", amount=90)
        for _ in range(2):
            raw = edit_room_cue_action(raw, cls.room, cls.owner, "steps", "append",
                                       kind=ROOM_CUE_START, target_id=cls.worker)
        cls.raw = raw

    def save(self, raw, position, number):
        where = self.room, self.owner, (), position
        current = nested_cue_input_selection(raw, *where)
        self.assertIn(("Temporärer Wert: EigeneMessung", "local:EigeneMessung"),
                      nested_cue_result_choices(*current[:3]))
        raw = save_nested_cue_input(raw, *where, current[-1], "Messwert", "number", number)
        current = nested_cue_input_selection(raw, *where)
        return save_nested_cue_result(raw, *where, current[-1], "local:EigeneMessung")

    def test_return_has_own_locals_and_does_not_read_shared_result(self):
        raw = self.save(self.save(self.raw, 1, 23), 2, 69)
        doc = parse_document(raw)
        self.assertEqual(raw, canonical_json(doc))
        owner = next(c for c in doc.room_cues if c.id == self.owner)
        worker = next(c for c in doc.room_cues if c.id == self.worker)
        self.assertIn(DelayStep(2), worker.steps)
        self.assertEqual(awaited_slot_count(owner.steps, {self.worker: worker}), 2)
        room = next(item for item in doc.rooms if item.name == self.room)
        text = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            inventory_rooms=doc.rooms, room_cues=doc.room_cues)
        self.assertIn("int ASAwaitLocal0;", text)
        self.assertIn("int ASAwaitLocal1;", text)
        self.assertNotIn("int ASAwaitLocal2;", text)
        self.assertNotIn("VAR_RETURN", text)
        self.assertIn("ASAwaitLocal0 = 23;", text)
        self.assertIn("ASAwaitLocal0 = 69;", text)
        self.assertEqual(text.count("ASAwaitLocal1 = 0;"), 2)
        self.assertEqual(text.count("ASCueLocal0 = ASAwaitLocal1;"), 2)
        self.assertLess(text.index("ASAwaitLocal0 = 23;"), text.index("delaySeconds(2);"))
        self.assertLess(text.index("delaySeconds(2);"), text.index("ASCueLocal0 = ASAwaitLocal1;"))

    def test_independent_start_legacy_roundtrip_and_selection_ticket(self):
        raw = self.save(self.raw, 1, 23)
        where = self.room, self.owner, (), 1
        current = nested_cue_input_selection(raw, *where)
        with self.assertRaisesRegex(ValueError, "erneut wählen"):
            save_nested_cue_result(raw + "\n", *where, current[-1], "independent")
        updated = save_nested_cue_result(raw, *where, current[-1], "independent")
        self.assertNotIn("await_result", updated)
        self.assertNotIn("result_target", updated)
        self.assertEqual(nested_cue_input_selection(updated, *where)[2].argument_bindings, (("Messwert", 23),))

    def test_only_real_native_slot_limit_applies(self):
        self.assertEqual(CueLocalLayout(tuple("abcdefghijklm"), (), True, False, 2).repeat_address(), 0x400F)
        with self.assertRaisesRegex(ValueError, "17 lokale Plätze"):
            CueLocalLayout(tuple("abcdefghijklm"), (), True, True, 2)

    def test_independent_worker_handoff_cannot_be_made_joined(self):
        raw = self.save(self.raw, 1, 23)
        doc = parse_document(raw)
        changed = tuple(replace(cue, repetitions=2) if cue.id == self.worker else cue for cue in doc.room_cues)
        with self.assertRaisesRegex(ValueError, "ohne eigene Wiederholung"):
            parse_document(canonical_json(replace(doc, room_cues=changed)))
