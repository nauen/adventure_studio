"""Station 7 exercise: sample a pointed-to verb without clicking it."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_verb_presentation import VERB_PRESENTATION_KIND
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
VALUE = "HoverAction"
READ_ACTION = "Pull"
READY, HIT, EMPTY = "#be843b", "#75cd89", "#cf5667"


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    def step(verb, kind, target=None, amount=None, color=None, panel=PANEL):
        nonlocal raw
        raw = append_sequence_step(raw, ROOM, panel, verb, kind, None, None, target, amount, subtitle=color)

    step("Open", VERB_PRESENTATION_KIND, "verb:LookAt", "available")
    step("Open", "Spielvariable setzen", "var:" + VALUE, 0)
    step("Close", VERB_PRESENTATION_KIND, "verb:LookAt", "disabled")
    step(READ_ACTION, "Warten", amount=2)
    step(READ_ACTION, "Warten", amount=1)
    step(READ_ACTION, "Raumfarbe setzen", amount=9, color=READY)

    for color, operator, value in ((HIT, ">=", 1), (EMPTY, "==", 0)):
        step("Open", "Raumfarbe setzen", amount=9, color=color, panel="AlarmPanel")
        raw = set_sequence_condition(raw, f"{ROOM}|AlarmPanel|Open", "var:" + VALUE, value, operator)
    return story, raw
