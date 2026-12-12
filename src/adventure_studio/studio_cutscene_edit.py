"""Timeline reordering keeps the normal action editor's validation and scope."""
from dataclasses import dataclass

from .scumm_project import parse_document
from .studio_sequences import _identity, modify_sequence_step


MOVE_OFFSET = {"Nach oben": -1, "Nach unten": 1}


def _authored_steps(raw, selection):
    for sequence in parse_document(raw).interaction_sequences:
        if not sequence.story_generated and _identity(sequence) == selection:
            return sequence.steps
    raise ValueError("Bitte eine bearbeitbare Szene auswählen.")


@dataclass(frozen=True)
class CutsceneMove:
    selection: str
    previous_index: int
    current_index: int
    expected_steps: tuple


def move_cutscene_step(raw, selection, index, direction):
    if direction not in MOVE_OFFSET or type(index) is not int:
        raise ValueError("Bitte einen Schritt zum Verschieben wählen.")
    _authored_steps(raw, selection)
    changed = modify_sequence_step(raw, selection, index, direction)
    current = index + MOVE_OFFSET[direction]
    return changed, current, CutsceneMove(selection, index, current, _authored_steps(changed, selection))


def undo_cutscene_move(raw, selection, command: CutsceneMove):
    if command.selection != selection:
        raise ValueError("Für diese Szene ist keine Verschiebung zum Rückgängigmachen gewählt.")
    if _authored_steps(raw, selection) != command.expected_steps:
        raise ValueError("Der Ablauf wurde inzwischen geändert. Die Verschiebung blieb erhalten.")
    reverse = "Nach oben" if command.current_index > command.previous_index else "Nach unten"
    return modify_sequence_step(raw, selection, command.current_index, reverse), command.previous_index
