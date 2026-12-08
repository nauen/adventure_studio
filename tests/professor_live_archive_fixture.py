"""Existing Professor game with visible, independently driven archive witnesses."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_state_list, set_sequence_condition
from examples.build_professor import EXAMPLE, author_project


# (stationery object, action, changes to known test values, expected notebook match,
#  expected code after requesting the ordered selection at the notebook)
CASES = (
    ("Photo", "Open", {"LiveCode": 41, "TestCode": 41, "RegisterSlot": 1, "SelectionIndex": 2, "LiveFallback": -9}, True, 41),
    ("Photo", "Close", {"LiveCode": 7, "TestCode": 41, "RegisterSlot": 3, "SelectionIndex": 2, "LiveFallback": -10}, False, 7),
    ("Photo", "Pull", {"TestCode": 0, "RegisterSlot": 0, "SelectionIndex": 3, "LiveFallback": -9}, False, -9),
    ("Photo", "Push", {"TestCode": 12, "RegisterSlot": 2, "SelectionIndex": 3, "LiveFallback": -10}, True, 12),
    ("Notebook", "Open", {"TestCode": 83, "RegisterSlot": 3, "SelectionIndex": 1}, True, 83),
    ("Notebook", "Close", {"TestCode": 0, "RegisterSlot": 3, "SelectionIndex": 4}, False, -10),
)

RESULT_ROWS = {41: 37, 7: 54, -9: 71, 12: 88, 83: 105, -10: 122}
MATCH_ROW = 20
MEMBER_LABELS = ("Variable: LiveCode", "Werteliste: Archivregister · Platz aus RegisterSlot")
ACTION_LABEL = "Wert anhand einer Auswahl setzen"


def make_fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, list_id = save_state_list(raw, None, "Archivregister", (7, 12))
    for hotspot, verb, changes, _, _ in CASES:
        for name, value in changes.items():
            raw = append_sequence_step(raw, "Office", hotspot, verb, "Spielvariable setzen",
                                       None, None, f"var:{name}", value)
    raw = append_sequence_step(raw, "Office", "Notebook", "Push", "Spielvariable setzen",
                               None, None, "var:ChosenCode", 111)
    raw = append_sequence_step(raw, "Office", "Notebook", "LookAt", "Raummeldung anzeigen",
                               None, None, None, None, 180, MATCH_ROW, subtitle="ZUGANG")
    for value, row in RESULT_ROWS.items():
        raw = append_sequence_step(raw, "Office", "Photo", "LookAt", "Raummeldung anzeigen",
                                   None, None, None, None, 180, row, subtitle=f"AUSWAHL {str(value).replace('-', 'MINUS ')}")
        raw = set_sequence_condition(raw, "Office|Photo|LookAt", "var:ChosenCode", value)
    return canonical_studio_project(story, raw), list_id
