"""Normal Station 7 interactions for the game-wide scene boundary proof."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, edit_room_cue_action, save_room_cue, sequence_scene_input_context,
    set_sequence_scene_input, set_sequence_skippable,
)
from examples.build_station import EXAMPLE, author_project

ROOM, TARGET = "Service", "StatusPanel"
TOTAL, INSIDE = "var:Szenensumme", "var:BeiSzenenaktion"
ROUTINES = (("Szenenbeginn zählen", 1), ("Szenenende zählen", 10))


def source():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for title, increment in ROUTINES:
        raw, cue = save_room_cue(raw, ROOM, None, title, scope="game")
        raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Spielvariable ändern",
                                   target_id=TOTAL, amount=increment)
    for verb in ("Open", "Pull"):
        raw = append_sequence_step(raw, ROOM, TARGET, verb, "Wert übernehmen",
                                   TOTAL, None, INSIDE, None)
        raw = append_sequence_step(raw, ROOM, TARGET, verb, "Raummeldung anzeigen",
                                   None, None, None, None, 120, 45, subtitle="SZENE LAEUFT")
        raw = append_sequence_step(raw, ROOM, TARGET, verb, "Warten",
                                   None, None, None, 7)
        key = f"{ROOM}|{TARGET}|{verb}"
        raw = set_sequence_skippable(raw, key, True)
        if verb == "Pull":
            raw = set_sequence_scene_input(raw, key, True, True, sequence_scene_input_context(raw, key))
    for verb, variable, label in (("LookAt", TOTAL, "SUMME "), ("Close", INSIDE, "IN DER SZENE ")):
        raw = append_sequence_step(raw, ROOM, TARGET, verb, "Raummeldung anzeigen",
                                   variable, None, None, None, 120, 68, subtitle=label)
    return story, raw
