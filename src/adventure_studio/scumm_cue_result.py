"""Contract for reading the shared native result before the scheduler runs."""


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
