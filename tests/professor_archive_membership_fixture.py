"""Fixture for the normal Professor archive-code condition; not product proof."""
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, save_state_list
from examples.build_professor import EXAMPLE, author_project


MEMBERS = (41, 7, 83)
# The player selects a code and invokes the same Notebook action after each.
# The separate 12 branch proves the UI did not duplicate three conditions.
CODE_CASES = (
    ("Photo", "Open", 41, "ARCHIV OFFEN"),
    ("Photo", "Close", 7, "ARCHIV OFFEN"),
    ("Photo", "Pull", 83, "ARCHIV OFFEN"),
    ("Notebook", "Open", 12, "ERSATZABTEIL"),
    ("Photo", "Push", -9, None),
)
# Equal guards in the first two columns: suitable to share one verb iff
# their native outcome sets are disjoint, not iff their labels differ.
OVERLAP_CASES = (
    (MEMBERS, "==", 12, False),
    (MEMBERS, "==", 7, True),
    (MEMBERS, ">=", 41, True),
    (MEMBERS, "<", 7, False),
    ((41, 7, 7, 83), "==", 12, False),
    ((41, 7, 7, 83), "==", 7, True),
)
# Invalid dynamic reads must not alias an adjacent member or become zero.
LIST_VALUES = (7, 12)
LIST_CASES = (
    ("Notebook", "Push", 1, True),
    ("Notebook", "Pull", 2, False),
    ("Notebook", "Close", 0, False),
    ("Photo", "LookAt", 3, False),
)


def source_project():
    """Prefill ordinary stimuli only; author both kinds of guard in the UI."""
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, list_id = save_state_list(raw, None, "Archivregister", LIST_VALUES)
    for hotspot, verb, code, _ in CODE_CASES:
        raw = append_sequence_step(raw, "Office", hotspot, verb,
                                   "Spielvariable setzen", None, None, "var:Code", code)
    for hotspot, verb, slot, _ in LIST_CASES:
        raw = append_sequence_step(raw, "Office", hotspot, verb,
                                   "Spielvariable setzen", None, None, "var:Lesefach", slot)
    return canonical_studio_project(story, raw), list_id
