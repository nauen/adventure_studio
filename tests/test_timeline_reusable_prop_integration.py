"""The future Station timeline and the current room-prop editor share one saved model."""
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_native_timeline import project_timeline, resolve_timeline_cue
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, replace_sequence_step, sequence_step_fields,
)
from test_reusable_room_prop import KIND, ROOM, TARGET, station
from test_studio_native_timeline_projection import IDENTITY


class TimelinePropContract(unittest.TestCase):
    def test_interleaved_room_and_timeline_edit_roundtrip(self):
        story, raw = station()
        doc = parse_document(raw)
        camera = next(cue for cue in project_timeline(doc, IDENTITY).cues
                      if cue.title == "Kamera zu X=480")
        placed = append_sequence_step(raw, ROOM, "StatusPanel", "Open", KIND,
                                      None, None, TARGET, None, 112, 80)
        _, reopened = parse_studio_project(canonical_studio_project(story, placed))
        ordinal = resolve_timeline_cue(parse_document(reopened), IDENTITY, camera.token)
        edited = replace_sequence_step(reopened, IDENTITY, ordinal,
                                       "Kamera schwenken", None, None, None, 1, 472)
        _, saved = parse_studio_project(canonical_studio_project(story, edited))
        parsed = parse_document(compose_story_project(story, saved))
        self.assertIn("Kamera zu X=472", [cue.title for cue in project_timeline(parsed, IDENTITY).cues])

        placement = project_timeline(parsed, "Service|StatusPanel|Open").cues[0]
        self.assertEqual(placement.step_type, "MoveObjectStep")
        selected = resolve_timeline_cue(parsed, "Service|StatusPanel|Open", placement.token)
        self.assertEqual(sequence_step_fields(saved, "Service|StatusPanel|Open", selected)[3:7],
                         (TARGET, 1, 112, 80))
        sources = {room.name: inject_interaction_sequences(
            scummc_room_source(room), room.name, parsed.interaction_sequences,
            parsed.actors, parsed.costumes, room, inventory_rooms=parsed.rooms,
        ) for room in parsed.rooms if room.name in ("Service", "Airlock")}
        self.assertIn(f"loadFlObject({TARGET},Control);", sources["Service"])
        self.assertNotIn(TARGET, sources["Airlock"])
        self.assertIn("panCameraTo(472);", sources["Airlock"])


if __name__ == "__main__":
    unittest.main()
