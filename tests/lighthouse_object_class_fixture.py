"""Supply the existing lock/unlock actions, not the new read conditions."""
from pathlib import Path
import sys

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step

NEUTRAL = "#565862"


def create(source, target):
    story, raw = parse_studio_project(source.read_text())
    for verb, kind in (("Pull","Objekt unanklickbar"), ("Close","Objekt anklickbar")):
        raw = append_sequence_step(raw,"LanternRoom","LampCover",verb,kind,
                                   None,None,"LightSwitch",None)
        raw = append_sequence_step(raw,"LanternRoom","LampCover",verb,"Raumfarbe setzen",
                                   None,None,None,12,subtitle=NEUTRAL)
    target.write_text(canonical_studio_project(story,raw))


if __name__ == "__main__":
    create(Path(sys.argv[1]),Path(sys.argv[2]))
