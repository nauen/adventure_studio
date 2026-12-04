from pathlib import Path
import tempfile
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    author_room_walkbox, replace_sequence_step, sequence_steps,
    append_sequence_step, duplicate_sequence_variant, sequence_condition_fields,
    set_sequence_condition,
)
from adventure_studio.studio_walkbox_history import WalkboxHistory, record_walkbox_edit, redo_walkbox_edit, undo_walkbox_edit
from adventure_studio.studio_walkbox_exchange import export_room_walkbox_exchange, preview_room_walkbox_exchange
from adventure_studio.studio_walkbox_lifecycle import remove_room_walkbox
from station_assigned_walkbox_fixture_contract import prepare


BOX = "native:actor-on-walkbox:SpeakerRobot:"
ACTION = "Service|StatusPanel|Open"


class NativeWalkboxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            _, original = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        cls.raw = append_sequence_step(prepare(original), "Service", "StatusPanel", "Open",
                                       "Objektzustand setzen", None, None, "StatusPanel", 0)

    def test_roundtrip_compiler_complement_and_room_test(self):
        raw = set_sequence_condition(self.raw, ACTION, BOX+"2", 1)
        key = f"{ACTION}|{BOX}2|1"
        self.assertEqual(sequence_condition_fields(raw,key),(BOX+"2",1))
        raw = duplicate_sequence_variant(raw,key,BOX+"2",0)
        doc = parse_document(raw)
        self.assertEqual(canonical_json(doc),raw)
        room = next(r for r in doc.rooms if r.name == "Service")
        s = inject_interaction_sequences(scummc_room_source(room),room.name,
                                         doc.interaction_sequences,doc.actors,
                                         doc.costumes,room,doc.sound_assets)
        native = "(getActorRoom(SpeakerRobot) == VAR_ROOM && getActorWalkBox(SpeakerRobot) == 2)"
        self.assertIn(f"if({native})",s)
        self.assertIn(f"if(!{native})",s.replace("else if","if"))

    def test_disjoint_assignments_reject_overlap(self):
        raw = set_sequence_condition(self.raw,ACTION,BOX+"2",1)
        key=f"{ACTION}|{BOX}2|1"
        two=duplicate_sequence_variant(raw,key,BOX+"1",1)
        self.assertIsNotNone(duplicate_sequence_variant(two,key,"native:actor-in-current-room:SpeakerRobot",0))
        for target,state in ((BOX+"1",0),("native:actor-in-current-room:SpeakerRobot",1)):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError,"overlapping"):
                duplicate_sequence_variant(raw,key,target,state)

    def test_invalid_box_and_safe_deletion(self):
        for suffix in ("0","3","2;stopMusic()","x"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                set_sequence_condition(self.raw,ACTION,BOX+suffix,1)
        raw=set_sequence_condition(self.raw,ACTION,BOX+"2",1)
        with self.assertRaisesRegex(ValueError,"Walkbox 2"):
            remove_room_walkbox(raw,"Service",2)
        smaller=remove_room_walkbox(raw,"Service",1)
        self.assertEqual(sequence_condition_fields(smaller,f"{ACTION}|{BOX}1|1"),(BOX+"1",1))


    def test_undo_redo_keep_the_referenced_box_and_independent_edit(self):
        raw = set_sequence_condition(self.raw,ACTION,BOX+"2",1)
        smaller = remove_room_walkbox(raw,"Service",1)
        history = record_walkbox_edit(WalkboxHistory(),raw,smaller,"Service")
        new_key=f"{ACTION}|{BOX}1|1"
        smaller=replace_sequence_step(smaller,new_key,0,"Objektzustand setzen",None,None,"StatusPanel",1)
        restored,history=undo_walkbox_edit(history,smaller,"Service")
        original_key=f"{ACTION}|{BOX}2|1"
        self.assertEqual(sequence_condition_fields(restored,original_key),(BOX+"2",1))
        self.assertEqual(sequence_steps(restored,original_key),("Objekt StatusPanel: Zustand 1",))
        redone,_=redo_walkbox_edit(history,restored,"Service")
        self.assertEqual(sequence_steps(redone,new_key),("Objekt StatusPanel: Zustand 1",))

    def test_import_cannot_silently_change_a_referenced_polygon(self):
        raw = set_sequence_condition(self.raw,ACTION,BOX+"2",1)
        changed = author_room_walkbox(self.raw,"Service",2,"160,75;305,75;305,144;160,144")
        payload = export_room_walkbox_exchange(changed,"Service")
        with self.assertRaisesRegex(ValueError,"Import würde die Walkbox der Bedingung"):
            preview_room_walkbox_exchange(raw,"Service",payload)
        preview_room_walkbox_exchange(raw,"Service",export_room_walkbox_exchange(raw,"Service"))
