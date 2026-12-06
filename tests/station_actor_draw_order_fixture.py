"""Station 7 begins unchanged; Open establishes a deliberate overlap."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"
KIND = "Zeichenreihenfolge der Figur ändern"
ACTOR = "SpeakerRobot"
# In the supported interpreter path the native positive layer lowers the
# actor's sort key, so the existing technician becomes the foreground.
TARGETS = {"Pull": 1, "Close": 0}


def input_project():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for actor, x, y in (("SpeakerTechnician", 80, 127), (ACTOR, 90, 130)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Open", "Actor versetzen",
                                   actor, None, None, None, x, y)
    return canonical_studio_project(story, raw)


def expected_native(raw):
    for verb, layer in TARGETS.items():
        raw = append_sequence_step(raw, ROOM, PANEL, verb, KIND, ACTOR, None, None, layer)
    return raw
