"""Existing Station 7 with ordinary signal stimuli for the planned tolerance check."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project


ROOM = "Service"
MEASUREMENT = ("StatusPanel", "Pull")
RESULT = "RelayGap"
# The player selects a stimulus, requests a measurement, then examines the
# status panel. Each stimulus resets the displayed value so a stale result
# from the previous measurement cannot satisfy either side of the check.
CASES = (
    ("StatusPanel", "Open", 45, 3, True),
    ("StatusPanel", "Close", 48, 0, True),
    ("Relay", "Open", 51, 3, True),
    ("Relay", "Close", 52, 4, False),
    ("AlarmPanel", "Close", 44, 4, False),
)
WITNESSES = (("<=", 3, "SIGNAL SYNCHRON", 20), ("==", 4, "SIGNALABSTAND", 37),
             ("==", 99, "MESSUNG AUSSTEHEND", 54))


def make_fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for hotspot, verb, relay, _, _ in CASES:
        for name, value in (("ReactorSignal", 48), ("RelaySignal", relay), (RESULT, 99)):
            raw = append_sequence_step(raw, ROOM, hotspot, verb, "Spielvariable setzen",
                                       None, None, f"var:{name}", value)
    for comparison, threshold, text, y in WITNESSES:
        raw = append_sequence_step(raw, ROOM, "StatusPanel", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 188, y, subtitle=text)
        raw = set_sequence_condition(raw, f"{ROOM}|StatusPanel|LookAt",
                                     f"var:{RESULT}", threshold, comparison)
    # No measurement is injected: the new step must be authored in Studio.
    return canonical_studio_project(story, raw)
