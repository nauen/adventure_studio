"""Use the stored-text resource in the existing room notice, not fixed copied strings."""
from functools import partial
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_live_caption import CAPTION_SET_KIND
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project
from station_live_state_notice_scenario import PANEL, POSITION, ROOM, VARIABLE


NAME = "Wartungsstatus"
PREFIX, SUFFIX = "Status (100%): ", "."
STATES = ((None, "unset", ""), ("Open", "first", "Ready"), ("Close", "changed", "Stopped at 50%"))


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for index, (control, _, contents) in enumerate(STATES):
        if control is not None:
            raw = append_sequence_step(raw, ROOM, PANEL, control, CAPTION_SET_KIND,
                                       None, None, NAME, None, subtitle=contents)
            raw = append_sequence_step(raw, ROOM, PANEL, control, "Spielvariable setzen",
                                       None, None, "var:" + VARIABLE, index)
        raw = append_sequence_step(raw, ROOM, PANEL, "LookAt", ROOM_NOTICE_KIND,
                                   None, None, None, None, *POSITION, subtitle=PREFIX + contents + SUFFIX)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|LookAt", "var:" + VARIABLE, index)
    return story, append_sequence_step(raw, ROOM, PANEL, "Pull", "Warten", None, None, None, 1)


def run(output):
    from gradio_browser_v6_live_state_notice import run as browser
    from replay_station_v6_live_state_notice import observe_live_state_notice, run as native

    browser(output, make_seed=seed, ref="caption:" + NAME, option=f"Textwert: {NAME}", before=PREFIX, after=SUFFIX)
    native(output, observer=partial(observe_live_state_notice,
                                    cases=tuple((verb, name) for verb, name, _ in STATES)))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
