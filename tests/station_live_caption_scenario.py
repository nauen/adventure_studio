"""One real action slot that receives two texts through the same saved value."""

from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_live_caption import CAPTION_APPLY_KIND, CAPTION_CLEAR_KIND, CAPTION_SET_KIND
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_custom_verb
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
CAPTION, VERB, ACTION_LABEL = "SignalCaption", "ASCustomVerb0", "Scannen"
ACTIONS = (
    (PANEL, "Open", CAPTION_SET_KIND, "SUCHEN"),
    (PANEL, "Pull", CAPTION_APPLY_KIND, None),
    (PANEL, "Close", CAPTION_SET_KIND, "MESSEN"),
    (PANEL, "LookAt", CAPTION_APPLY_KIND, None),
    ("AlarmPanel", "Close", CAPTION_CLEAR_KIND, None),
)
GREEN = (138, 178, 67)


def seed():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, action = save_custom_verb(raw, None, ACTION_LABEL, 10, 192, ord("z"))
    assert action == VERB
    raw = append_sequence_step(raw, ROOM, PANEL, VERB, "Raumfarbe setzen", None, None, None, 9,
                               subtitle="#8ab243")
    return story, raw
