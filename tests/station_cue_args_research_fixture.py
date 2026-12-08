"""Research only: prepare a source witness for native cue argument copy."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import (
    COPY_GAME_VALUE_KIND, ROOM_CUE_START, append_sequence_step, edit_room_cue_action,
    save_room_cue, set_sequence_condition,
)
from examples.build_station import EXAMPLE, author_project

ROOM = "Service"
PANEL = "StatusPanel"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, ROOM, None, "Wartungsabfrage")
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind="Warten", amount=4)
    raw = edit_room_cue_action(raw, ROOM, cue, "steps", "append", kind=COPY_GAME_VALUE_KIND,
                               target_id="var:ProbeResult", source="var:ProbeInput")
    for verb, level in (("Pull", 7), ("Open", 41)):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                   None, None, "var:ProbeInput", level)
        color = "#8ab243" if level == 7 else "#be843b"
        raw = append_sequence_step(raw, ROOM, PANEL, verb, "Raumfarbe setzen", None, None,
                                   None, 9, subtitle=color)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, ROOM_CUE_START, None, None, cue, None)
    for result, text, y in ((7, "CAPTURED SEVEN", 28), (41, "CAPTURED FORTY ONE", 54)):
        raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Raummeldung anzeigen",
                                   None, None, None, None, 120, y, subtitle=text)
        raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Close", "var:ProbeResult", result)
    return story, raw


def with_native_argument(source):
    decl = r"local script (ASRoomCue[A-Za-z0-9_]+)\(\) \{\n        delaySeconds\(4\);\n        ASGameVar_ProbeResult = ASGameVar_ProbeInput;"
    matches = list(re.finditer(decl, source))
    assert len(matches) == 1, len(matches)
    name = matches[0].group(1)
    source = re.sub(decl, f"local script {name}(int capturedLevel) {{\n"
                          "        delaySeconds(4);\n        ASGameVar_ProbeResult = capturedLevel;", source)
    before = f"if (!isScriptRunning({name})) {name}();"
    assert source.count(before) == 2, source.count(before)
    return source.replace(before, f"if (!isScriptRunning({name})) {name}(ASGameVar_ProbeInput);")

