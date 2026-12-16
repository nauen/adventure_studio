"""Reevaluate ordinary puzzle state at a point in a running background cue."""
from dataclasses import dataclass
import re

from .scumm_game_state_sample import game_state_expression, object_state_subject

CONTINUE_CUE_KIND = "Ablauf nur fortsetzen, wenn"
BRANCH_CUE_KIND = "Wenn …, sonst …"
COMPARISONS = (("gleich", "=="), ("ungleich", "!="),
               ("kleiner als", "<"), ("höchstens", "<="),
               ("größer als", ">"), ("mindestens", ">="))
OPERATORS = frozenset(key for _, key in COMPARISONS)


def _identifier(name):
    return isinstance(name, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", name) is not None


LOCAL_CUE_VALUE_PREFIX = "local:"


def local_cue_value(operand):
    if isinstance(operand, str) and operand.startswith(LOCAL_CUE_VALUE_PREFIX):
        name = operand[len(LOCAL_CUE_VALUE_PREFIX):]
        if name and name == name.strip():
            return name
    return None


def cue_operand_from_form(operand):
    if local_cue_value(operand) is not None or game_state_expression(operand) is not None:
        return operand
    if isinstance(operand, str) and operand.startswith("var:") and _identifier(operand[4:]):
        return operand[4:]
    raise ValueError("Bitte einen Spielwert, temporären Wert oder tatsächlichen Spielzustand wählen.")


def cue_operand_to_form(operand):
    return operand if local_cue_value(operand) is not None or game_state_expression(operand) is not None else "var:" + operand


def cue_operand_description(operand):
    if subject := object_state_subject(operand):
        return "Objektzustand " + subject
    if game_state_expression(operand) is not None:
        return "Inventaranzahl " + operand.split(":", 1)[1]
    name = local_cue_value(operand)
    return f"temporär: {name}" if name is not None else operand


def _value_reference(operand):
    return _identifier(operand) or local_cue_value(operand) is not None or game_state_expression(operand) is not None


@dataclass(frozen=True)
class CueComparison:
    name: str
    operator: str
    value: int | str

    def __post_init__(self):
        from .scumm_project import is_puzzle_flag, puzzle_flag_label

        if is_puzzle_flag(self.name):
            puzzle_flag_label(self.name)
            if self.operator != "==" or type(self.value) is not int or self.value not in (0, 1):
                raise ValueError("Spielmarke: gesetzt oder nicht gesetzt wählen.")
            return
        if not _value_reference(self.name):
            raise ValueError("Für die Bedingung einen vorhandenen Spielwert wählen.")
        if not isinstance(self.operator, str) or self.operator not in OPERATORS:
            raise ValueError("Einen gültigen Vergleich für den Ablauf wählen.")
        if not (type(self.value) is int and -32768 <= self.value <= 32767 or _value_reference(self.value)):
            raise ValueError("Einen darstellbaren SCUMM-Wert oder einen zweiten Spielwert wählen.")

    def describe(self):
        from .scumm_project import is_puzzle_flag, puzzle_flag_label

        if is_puzzle_flag(self.name):
            state = "gesetzt" if self.value else "nicht gesetzt"
            return f"Spielmarke {puzzle_flag_label(self.name)} {state}"
        return f"{cue_operand_description(self.name)} {self.operator} {cue_operand_description(self.value)}"

    def expression(self, native_symbol):
        lhs = native_symbol(self.name)
        rhs = native_symbol(self.value) if isinstance(self.value, str) else self.value
        return f"{lhs} {self.operator} {rhs}"


@dataclass(frozen=True)
class ContinueCueIf(CueComparison):
    def scummc(self, native_symbol):
        """A false check ends only this invocation, without cancel hooks."""
        return f"unless ({self.expression(native_symbol)}) return;"


@dataclass(frozen=True)
class BranchCue(CueComparison):
    when_true: tuple = ()
    when_false: tuple = ()

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.when_true, tuple) or not isinstance(self.when_false, tuple):
            raise ValueError("Für jeden Zweig eine geordnete Schrittliste wählen.")


def walk_cue_actions(steps):
    from .scumm_cue_cases import CueCases

    for step in steps:
        yield step
        if isinstance(step, BranchCue):
            yield from walk_cue_actions(step.when_true)
            yield from walk_cue_actions(step.when_false)
        elif isinstance(step, CueCases):
            for case in step.cases:
                yield from walk_cue_actions(case.steps)
            yield from walk_cue_actions(step.otherwise)


def cue_call_values(inputs, bindings, *, locals=()):
    """Resolve named start values without changing default global snapshots."""
    if not isinstance(bindings, tuple):
        raise ValueError("Für Ablauf-Startwerte bitte eine Liste von Eingaben wählen.")
    overrides = {}
    for pair in bindings:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("Ein Startwert braucht Eingabe und Wert.")
        name, value = pair
        if not _identifier(name) or name not in inputs or name in overrides:
            raise ValueError("Bitte vorhandene Eingaben des Ablaufs jeweils einmal wählen.")
        # ScummC's signed script word encodes literal integers; a named
        # game's existing variable is read directly at the call site.
        if not (type(value) is int and -32768 <= value <= 32767 or
                isinstance(value, str) and value.startswith("var:") and _identifier(value[4:])
                or local_cue_value(value) in locals):
            raise ValueError("Der Startwert braucht einen SCUMM-Wert oder einen vorhandenen Spielwert.")
        overrides[name] = value
    return tuple(overrides.get(name, f"var:{name}") for name in inputs)
