"""ST06 preparation: compare future timeline edits against the accepted Station project."""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import DelayStep, PanCameraStep, WalkActorStep, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, replace_sequence_step


ACCEPTED_STATION_SHA = "ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c"
EVACUATION = ("Airlock", "EvacuationPanel", "Push")
IDENTITY = "Airlock|EvacuationPanel|Push|var:AirlockOpened|1|==|and|var:EvacuationReady|==|0"


def _room_source(document, room_name):
    room = next(room for room in document.rooms if room.name == room_name)
    return inject_interaction_sequences(
        scummc_room_source(room), room.name, document.interaction_sequences,
        document.actors, document.costumes, room, document.sound_assets,
    )


class StationTimelineBaselineTest(unittest.TestCase):
    def test_existing_sequence_can_be_compared_without_replacing_station_or_its_ending(self):
        with TemporaryDirectory() as temporary:
            saved = author_project(EXAMPLE.read_text(encoding="utf-8"), Path(temporary))
        self.assertEqual(sha256(saved.encode()).hexdigest(), ACCEPTED_STATION_SHA)
        story, native = parse_studio_project(saved)
        before = parse_document(compose_story_project(story, native))
        sequence = next(
            s for s in before.interaction_sequences if (s.room, s.hotspot_id, s.verb) == EVACUATION
        )
        self.assertTrue(sequence.skippable)
        self.assertEqual(len(sequence.steps), 21)
        self.assertEqual(
            [sequence.steps[i] for i in (3, 4, 7, 11)],
            [WalkActorStep("SpeakerPilot", 504, 132), DelayStep(3), PanCameraStep(480), DelayStep(6)],
        )

        # A comparator built with today's editor API, not the future browser
        # acceptance path. Do not repair author downloads with this comparator.
        edited = replace_sequence_step(native, IDENTITY, 3, "Actor laufen lassen",
                                       "SpeakerPilot", None, None, None, x=512, y=132)
        edited = replace_sequence_step(edited, IDENTITY, 4, "Warten", None, None, None, 2)
        edited = replace_sequence_step(edited, IDENTITY, 7, "Kamera schwenken",
                                       None, None, None, None, x=472)
        edited = replace_sequence_step(edited, IDENTITY, 11, "Warten", None, None, None, 7)
        reopened_story, reopened_native = parse_studio_project(canonical_studio_project(story, edited))
        self.assertEqual(reopened_story, story)
        after = parse_document(compose_story_project(reopened_story, reopened_native))
        steps = list(sequence.steps)
        steps[3], steps[4] = WalkActorStep("SpeakerPilot", 512, 132), DelayStep(2)
        steps[7], steps[11] = PanCameraStep(472), DelayStep(7)
        self.assertEqual(after, replace(before, interaction_sequences=tuple(
            replace(s, steps=tuple(steps)) if s == sequence else s for s in before.interaction_sequences
        )))
        self.assertEqual(_room_source(after, "Service"), _room_source(before, "Service"))
        airlock = _room_source(after, "Airlock")
        for command in ("walkActorTo(SpeakerPilot, 512, 132);", "delaySeconds(2);",
                        "panCameraTo(472);", "delaySeconds(7);"):
            self.assertIn(command, airlock)
        self.assertNotIn("walkActorTo(SpeakerPilot, 504, 132);", airlock)
        self.assertNotIn("panCameraTo(480);", airlock)


if __name__ == "__main__":
    unittest.main()
