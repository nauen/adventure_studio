"""Supply two ordinary movement actions without preauthoring either condition."""
from pathlib import Path
import sys

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step

POSITIONS = (("initial", (160,64), None),
             ("boundary", (208,112), (414,562)),
             ("beyond", (248,128), (240,562)))


def create(source, target):
    story, raw = parse_studio_project(source.read_text())
    for verb, (_, (x,y), _) in zip(("Pull","Close"), POSITIONS[1:]):
        raw = append_sequence_step(raw,"LanternRoom","Back4",verb,"Objekt versetzen",
                                   None,None,"LampCover",None,x,y)
    target.write_text(canonical_studio_project(story,raw))


if __name__ == "__main__":
    create(Path(sys.argv[1]),Path(sys.argv[2]))
