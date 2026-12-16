"""Station 7 authoring fixture: two local objects, two native directions."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
OBJECTS = (("StatusPanel", "West", "W"), ("AlarmPanel", "Nord", "N"))
READ_ACTIONS = (("LookAt", "StatusPanel"), ("Pull", "AlarmPanel"))
VARIABLE = "ObservedDirection"
PREFIX = "OBJECT DIRECTION: "
POSITION = (100, 54)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for verb, value in (("Open", 0), ("Close", 3)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                   None, None, "var:" + VARIABLE, -9)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raummeldung anzeigen",
                                   None, None, None, None, *POSITION, subtitle=PREFIX + str(value))
    for verb, _ in READ_ACTIONS:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Warten", None, None, None, 1)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raummeldung anzeigen",
                                   "var:" + VARIABLE, None, None, None, *POSITION, subtitle=PREFIX)
    return story, raw
