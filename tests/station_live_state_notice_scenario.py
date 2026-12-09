"""Known literal counterparts for a live notice in the exact same scene."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VARIABLE = "ReactorPressure"
PREFIX, SUFFIX = "Pressure (100%): ", " bar"
POSITION = (100, 54)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for control, value in (("Open", 37), ("Close", -2)):
        raw = append_sequence_step(raw, ROOM, PANEL, control, "Spielvariable setzen",
                                   None, None, "var:" + VARIABLE, value)
        raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, *POSITION, subtitle=PREFIX + str(value) + SUFFIX)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + VARIABLE, value)
    raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Warten", None, None, None, 1)
    return story, raw
