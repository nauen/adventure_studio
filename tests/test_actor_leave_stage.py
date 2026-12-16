"""One authored NPC scene exit preserves subsequent actions and ordered Escape."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_actor_leave import ACTOR_LEAVE_KIND, ActorLeaveStep
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, sequence_step_fields, set_sequence_skippable
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL, ACTOR = "Service", "StatusPanel", "SpeakerRobot"
ID = f"{ROOM}|{PANEL}|Open"


def seed():
    with TemporaryDirectory() as work:
        return parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))


class ActorLeaveStageTest(unittest.TestCase):
    def test_roundtrip_guard_and_ordered_native_escape(self):
        story, raw = seed()
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Warten", None, None, None, 60)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_LEAVE_KIND, ACTOR, None, None, None)
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Spielvariable setzen", None, None, "var:Departure", 1)
        raw = set_sequence_skippable(raw, ID, True)
        reopened, raw = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, reopened)
        self.assertEqual(sequence_step_fields(raw, ID, 1)[:2], (ACTOR_LEAVE_KIND, ACTOR))
        doc = parse_document(raw)
        room = next(room for room in doc.rooms if room.name == ROOM)
        out = inject_interaction_sequences(scummc_room_source(room), ROOM, doc.interaction_sequences,
                                            doc.actors, doc.costumes, room, doc.sound_assets,
                                            inventory_rooms=doc.rooms)
        self.assertEqual(out.count(f"putActorAt({ACTOR}, 0, 0, 0);"), 2)
        self.assertEqual(out.count(f"if (VAR_EGO != {ACTOR} && getActorRoom({ACTOR}) == VAR_ROOM)"), 2)
        self.assertIn("ASCommittedSteps", out)
        for part in out.split(f"putActorAt({ACTOR}, 0, 0, 0);")[1:]:
            self.assertIn("ASGameVar_Departure = 1", part)

    def test_does_not_accept_unknown_or_code_like_actor(self):
        _, raw = seed()
        with self.assertRaisesRegex(ValueError, "vorhandene Figur"):
            append_sequence_step(raw, ROOM, PANEL, "Open", ACTOR_LEAVE_KIND, "NotAnActor", None, None, None)
        with self.assertRaises(ValueError):
            ActorLeaveStep("Actor);").scummc("")
