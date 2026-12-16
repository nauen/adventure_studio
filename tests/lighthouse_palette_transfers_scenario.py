"""Existing Workshop scene for real editor copy/swap authoring."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_skippable
from examples.build_lighthouse import EXAMPLE, author_project
from lighthouse_palette_transition_scenario import OBJECT, ROOM, VERB

BASE = ((120, 70, 180), (95, 60, 35), (240, 175, 95))
LIVE = (12, 34, 56)
PLACES = (6, 1, 2)


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for index, rgb in zip(PLACES, BASE, strict=True):
        raw = append_sequence_step(raw, ROOM, OBJECT, "Open", "Raumfarbe setzen",
                                   None, None, None, index, subtitle="#" + bytes(rgb).hex())
    raw = append_sequence_step(raw, ROOM, OBJECT, VERB, "Raumfarbe setzen",
                               None, None, None, PLACES[0], subtitle="#" + bytes(LIVE).hex())
    # Replace the one-second placeholders with the two live palette actions
    # through the ordinary form; long enough before and after each for Escape.
    for seconds in (3, 1, 3, 1, 3):
        raw = append_sequence_step(raw, ROOM, OBJECT, VERB, "Warten", None, None, None, seconds)
    raw = set_sequence_skippable(raw, f"{ROOM}|{OBJECT}|{VERB}", True)
    return story, raw
