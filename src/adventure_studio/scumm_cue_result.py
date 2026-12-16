"""Contracts for immediate results and results in a waiting caller frame."""


def validate_immediate_result(cue):
    from .scumm_cue_cases import CueCases
    from .scumm_cue_condition import BranchCue, walk_cue_actions
    from .scumm_project import CalculateGameValueStep, CueTemporaryValue, SetGameVariableStep

    if cue.result_value is None:
        raise ValueError(f"{cue.label}: Lege zuerst einen Ergebniswert fest.")
    # These action emitters execute expressions and writes without yielding
    # or transferring control. Traverse every arm, not just the first one.
    immediate = (BranchCue, CueCases, CalculateGameValueStep, CueTemporaryValue, SetGameVariableStep)
    if (cue.repetitions != 1 or cue.repeat_until_stopped or cue.handoff_to is not None
            or any(not isinstance(step, immediate) for step in walk_cue_actions(cue.steps))):
        raise ValueError(f"{cue.label}: Ein sofortiges Ergebnis braucht einen durchgehenden, "
                         "nicht wartenden Werteablauf ohne vorzeitigen Ausstieg.")

def validate_awaited_result(cue):
    from .scumm_cue_cases import CueCases
    from .scumm_cue_condition import BranchCue, walk_cue_actions
    from .scumm_frame_wait import WaitScriptUpdates
    from .scumm_project import CalculateGameValueStep, CueTemporaryValue, DelayStep, SetGameVariableStep

    if cue.result_value is None:
        raise ValueError(f"{cue.label}: Lege zuerst einen Ergebniswert fest.")
    # A joined call runs in the caller's slot. Values, decisions and waits
    # preserve that ownership; independent starts, cleanup and native exits
    # have a different lifecycle and must not silently acquire this meaning.
    actions = (BranchCue, CueCases, CalculateGameValueStep, CueTemporaryValue,
               DelayStep, WaitScriptUpdates, SetGameVariableStep)
    if (cue.repetitions != 1 or cue.repeat_until_stopped or cue.handoff_to is not None or cue.on_cancel
            or any(not isinstance(step, actions) for step in walk_cue_actions(cue.steps))):
        raise ValueError(f"{cue.label}: Für das gemeinsame Warten einen Ablauf mit Werten, Entscheidungen "
                         "und Wartepunkten ohne eigene Wiederholung, Übergabe oder Stoppaktionen wählen.")


def awaited_slot_count(cue, targets):
    """Reuse the same local scratch in mutually exclusive or successive calls."""
    from .scumm_cue_condition import walk_cue_actions
    from .scumm_project import RoomCueStep, room_cue_inputs, room_cue_temporaries

    return max((len(room_cue_inputs(targets[step.cue_id])) + len(room_cue_temporaries(targets[step.cue_id]))
                for step in walk_cue_actions(cue.steps) if isinstance(step, RoomCueStep) and step.await_result),
               default=0)
