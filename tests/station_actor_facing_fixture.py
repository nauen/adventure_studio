"""Supply only the old turn actions and their visual witness before UI authoring."""
from pathlib import Path
import sys

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from station_actor_direction_artwork import model_only_direction_costume
from station_actor_direction_visual_rehearsal import TURNS

NEUTRAL = "#737983"


def create(source, target):
    story, raw = parse_studio_project(source.read_text())
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = model_only_direction_costume(raw, target.parent / "png-inputs")
    for hotspot, verb, direction, _, _ in TURNS:
        raw = append_sequence_step(raw, "Service", hotspot, verb, "Actor drehen", "SpeakerRobot",
                                   None, None, None, direction=direction)
        raw = append_sequence_step(raw, "Service", hotspot, verb, "Raumfarbe setzen", None,
                                   None, None, 12, subtitle=NEUTRAL)
    target.write_text(canonical_studio_project(story, raw))


if __name__ == "__main__":
    create(Path(sys.argv[1]), Path(sys.argv[2]))
