"""Decide on actual object state or inventory without keeping a helper value."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_cue_condition import BRANCH_CUE_KIND, CONTINUE_CUE_KIND
from adventure_studio.scumm_project import game_variable_names, parse_document
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, edit_interaction_value_decision, edit_room_cue_action,
    save_room_cue, sequence_step_fields, set_sequence_skippable,
)
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, VERB = "Service", "StatusPanel", "Pull"
IDENTITY = f"{ROOM}|{PANEL}|{VERB}"
VISIBLE_TOOL = "object-state:Control::Tool"
ROBOT_ITEMS = "inventory-count:SpeakerRobot"


class NativeStateDecisionTest(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            _, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def source(self, doc):
        room = next(item for item in doc.rooms if item.name == ROOM)
        return inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, inventory_rooms=doc.rooms,
                                            room_cues=doc.room_cues)

    def test_running_interaction_checks_native_source_instead_of_an_extra_game_value(self):
        raw = append_sequence_step(self.raw, ROOM, PANEL, VERB, "Warten", None, None, None, 2)
        raw = edit_interaction_value_decision(raw, IDENTITY, (), "append",
                                             kind=BRANCH_CUE_KIND, target=VISIBLE_TOOL, amount=1)
        raw = edit_interaction_value_decision(raw, IDENTITY, ((1, "when_true"),), "append",
                                             kind=BRANCH_CUE_KIND, target=ROBOT_ITEMS, comparison=">", amount=0)
        raw = edit_interaction_value_decision(raw, IDENTITY, ((1, "when_true"), (0, "when_true")), "append",
                                             kind="Spielvariable setzen", target="var:Result", amount=10)
        raw = edit_interaction_value_decision(raw, IDENTITY, ((1, "when_false"),), "append",
                                             kind="Spielvariable setzen", target="var:Result", amount=20)
        raw = set_sequence_skippable(raw, IDENTITY, True)
        doc = parse_document(raw)
        self.assertEqual(sequence_step_fields(raw, IDENTITY, 1)[3], VISIBLE_TOOL)
        self.assertNotIn(VISIBLE_TOOL, game_variable_names(doc))
        self.assertNotIn(ROBOT_ITEMS, game_variable_names(doc))
        text = self.source(doc)
        self.assertLess(text.index("object Control::Tool;"), text.index("room Service {"))
        self.assertIn("getObjectState(Control::Tool) == 1", text)
        self.assertIn("getInventoryCount(SpeakerRobot) > 0", text)
        normal, skip = text.split("case Pull:", 1)[1].split("override", 1)
        self.assertLess(normal.index("delaySeconds(2);"), normal.index("getObjectState"))
        self.assertRegex(skip, r"(?s)ASCommittedSteps < 1.*getObjectState\(Control::Tool\) == 1")

    def test_running_named_cue_can_stop_based_on_actual_native_state(self):
        raw, cue = save_room_cue(self.raw, ROOM, None, "Wartungsprüfung", scope="game")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                                   kind=CONTINUE_CUE_KIND, target_id=VISIBLE_TOOL, amount=1, comparison="==")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append",
                                   kind="Spielvariable setzen", target_id="var:ToolReady", amount=1)
        self.assertIn("unless (getObjectState(Control::Tool) == 1) return;", self.source(parse_document(raw)))

    def test_unknown_native_sources_remain_invalid(self):
        raw = append_sequence_step(self.raw, ROOM, PANEL, VERB, "Warten", None, None, None, 2)
        for target in ("object-state:Control::Missing", "inventory-count:UnknownActor"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                edit_interaction_value_decision(raw, IDENTITY, (), "append",
                                                kind=BRANCH_CUE_KIND, target=target, amount=1)

    def test_multi_case_uses_the_same_qualified_native_source(self):
        from adventure_studio.scumm_cue_cases import CASES_CUE_KIND
        raw, cue = save_room_cue(self.raw, ROOM, None, "Wartungsprüfung", scope="game")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=CASES_CUE_KIND,
                                   target_id=VISIBLE_TOOL, subtitle="0,1")
        text = self.source(parse_document(raw))
        self.assertIn("switch (getObjectState(Control::Tool))", text)
        self.assertIn("object Control::Tool;", text)

    def test_escape_replays_a_preceding_local_object_write_before_its_read(self):
        raw = append_sequence_step(self.raw, ROOM, PANEL, VERB, "Warten", None, None, None, 2)
        raw = append_sequence_step(raw, ROOM, PANEL, VERB, "Objektzustand setzen", None, None, "Relay", 0)
        raw = edit_interaction_value_decision(raw, IDENTITY, (), "append",
                                             kind=BRANCH_CUE_KIND, target="object-state:Relay", amount=0)
        raw = edit_interaction_value_decision(raw, IDENTITY, ((2, "when_true"),), "append",
                                             kind="Spielvariable setzen", target="var:Result", amount=1)
        raw = set_sequence_skippable(raw, IDENTITY, True)
        override = self.source(parse_document(raw)).split("case Pull:", 1)[1].split("override", 1)[1]
        self.assertRegex(override, r"(?s)ASCommittedSteps < 1.*setObjectState\(Relay,0\);"
                                   r".*ASCommittedSteps < 2.*getObjectState\(Relay\) == 0")
