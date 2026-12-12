"""Remote room state is an ordinary object action, including on Escape."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_game_state_sample import GAME_STATE_VALUE_KIND
from adventure_studio.scumm_project import ObjectStateStep, parse_document
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, VERB = "Service", "StatusPanel", "Close"
IDENTITY = f"{ROOM}|{PANEL}|{VERB}"
KIND = "Objektzustand setzen"
REMOTE = "Control::Tool"


def append(raw, kind, target, amount, source=None):
    return append_sequence_step(raw, ROOM, PANEL, VERB, kind, source, None, target, amount)


class SetCrossRoomObjectStateTest(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as work:
            cls.story, cls.raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_roundtrip_preserves_native_remote_state_and_observation_order_on_escape(self):
        raw = append(self.raw, "Warten", None, 2)
        raw = append(raw, GAME_STATE_VALUE_KIND, "var:BeforeRemote", None, "object-state:" + REMOTE)
        raw = append(raw, KIND, REMOTE, 0)
        raw = append(raw, GAME_STATE_VALUE_KIND, "var:AfterRemote", None, "object-state:" + REMOTE)
        raw = set_sequence_skippable(raw, IDENTITY, True)
        _, reopened = parse_studio_project(canonical_studio_project(self.story, raw))
        doc = parse_document(reopened)
        action = next(item for item in doc.interaction_sequences if
                      (item.room, item.hotspot_id, item.verb) == (ROOM, PANEL, VERB))
        self.assertEqual(action.steps[2], ObjectStateStep(REMOTE, 0))
        self.assertEqual(sequence_step_fields(reopened, IDENTITY, 2)[3:5], (REMOTE, 0))
        room = next(item for item in doc.rooms if item.name == ROOM)
        source = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                               doc.actors, doc.costumes, room, inventory_rooms=doc.rooms)
        declaration = source.index(f"object {REMOTE};")
        self.assertLess(source.index("room Control;"), declaration)
        self.assertLess(declaration, source.index("room Service {"))
        # The fallback must not set the state before its authored before-read.
        normal, override = source.split("override", 1)
        for arm in (normal, override):
            before = arm.index(f"ASGameVar_BeforeRemote = getObjectState({REMOTE});")
            changed = arm.index(f"setObjectState({REMOTE},0);")
            after = arm.index(f"ASGameVar_AfterRemote = getObjectState({REMOTE});")
            self.assertLess(before, changed)
            self.assertLess(changed, after)
        self.assertIn("ASCommittedSteps < 2", override)
        self.assertNotIn("setObjectState(Tool,0);", override)

    def test_unknown_room_object_and_absent_third_frame_still_rejected(self):
        for target, state in (("Somewhere::Tool", 0), ("Control::Absent", 0),
                              ("Service::Relay", 1), (REMOTE, 3)):
            with self.subTest(target=target, state=state), self.assertRaises(ValueError):
                append(self.raw, KIND, target, state)
