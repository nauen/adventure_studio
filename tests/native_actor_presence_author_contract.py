"""RED contract for the next product package. Not part of current main tests."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, duplicate_sequence_variant, replace_sequence_step,
    sequence_choices, sequence_condition_fields, set_sequence_condition,
)

ACTOR = "SpeakerRobot"
KEY = f"native:actor-in-current-room:{ACTOR}"
BASE = "Airlock|HatchPanel|Open"


class ActorPresenceAuthoringContract(unittest.TestCase):
    def test_existing_actor_in_another_room_can_drive_an_actor_presence_condition(self):
        with TemporaryDirectory() as work:
            snapshot = author_project(EXAMPLE.read_text(), Path(work))
        story, raw = parse_studio_project(snapshot)
        original = parse_document(raw)
        self.assertEqual(next(a for a in original.actors if a.id == ACTOR).room, "Service")
        raw = append_sequence_step(raw, "Airlock", "HatchPanel", "Open", "Objektzustand setzen",
                                   None, None, "WindowPanel", 1)
        raw = set_sequence_condition(raw, BASE, KEY, 0)
        raw = duplicate_sequence_variant(raw, f"{BASE}|{KEY}|0", KEY, 1)
        raw = replace_sequence_step(raw, f"{BASE}|{KEY}|1", 0, "Objektzustand setzen",
                                    None, None, "WindowPanel", 2)
        reopened_story, reopened_raw = parse_studio_project(canonical_studio_project(story, raw))
        self.assertEqual(story, reopened_story)
        changed = parse_document(reopened_raw)
        variants = [a for a in changed.interaction_sequences if a.condition_native is not None]
        self.assertEqual({(item.condition_native.subject, item.condition_native.want)
                          for item in variants}, {(ACTOR, False), (ACTOR, True)})
        self.assertEqual(original, replace(changed, interaction_sequences=tuple(
            seq for seq in changed.interaction_sequences if seq not in variants)))
        self.assertEqual(sequence_condition_fields(reopened_raw, f"{BASE}|{KEY}|0"), (KEY, 0))
        self.assertTrue(any("SpeakerRobot" in label for label, _ in sequence_choices(reopened_raw)))
        with self.assertRaises(ValueError):
            set_sequence_condition(reopened_raw, f"{BASE}|{KEY}|0",
                                   "native:actor-in-current-room:EvacuationSignal", 0)
        airlock = next(a for a in changed.rooms if a.name == "Airlock")
        generated = inject_interaction_sequences(scummc_room_source(airlock), airlock.name,
                                                 changed.interaction_sequences, changed.actors,
                                                 changed.costumes, airlock, changed.sound_assets)
        self.assertIn(f"getActorRoom({ACTOR}) != VAR_ROOM", generated)
        self.assertIn(f"getActorRoom({ACTOR}) == VAR_ROOM", generated)
