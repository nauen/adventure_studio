"""One native calculation between two ordinary game-value operands."""
from dataclasses import dataclass
import re

from .scumm_cue_condition import local_cue_value
from .scumm_membership import ChoiceValue, membership_values


CALCULATE_GAME_VALUE_KIND = "Spielwert berechnen"
CALCULATION_OPERATORS = (("Addieren", "+"), ("Subtrahieren", "-"),
                         ("Multiplizieren", "*"), ("Ganzzahlig teilen", "/"))


def calculation_from_form(target, left, operator, right, *, cue_frame=False):
    if cue_frame and local_cue_value(target) is not None:
        name = target
    elif isinstance(target, str) and target.startswith("var:") and len(target) > 4:
        name = target[4:]
    else:
        raise ValueError("Bitte einen Ziel-Spielwert wählen.")

    def number_or_value(value):
        if isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+", value.strip()):
            return int(value)
        return value

    step = CalculateGameValueStep(name, number_or_value(left), operator, number_or_value(right))
    if not cue_frame and step.local_names():
        raise ValueError("Bitte einen Spielwert wählen; temporäre Werte gehören zum Hintergrundablauf.")
    return step


@dataclass(frozen=True)
class CalculateGameValueStep:
    name: str
    left: ChoiceValue
    operator: str
    right: ChoiceValue

    def __post_init__(self):
        if self.operator not in (code for _, code in CALCULATION_OPERATORS):
            raise ValueError("Eine Rechenart wählen.")
        values = membership_values(tuple(value for value in (self.left, self.right)
                                         if local_cue_value(value) is None))
        if any(isinstance(value, str) and (value == "var:" or value.startswith("var:local:"))
               for value in values):
            raise ValueError("Einen vorhandenen Spielwert als Eingabe wählen.")
        if self.operator == "/" and self.right == 0:
            raise ValueError("Der feste Teiler darf nicht null sein.")

    @staticmethod
    def _reference(value):
        return value if local_cue_value(value) is not None else value[4:]

    def references(self):
        return (self.name, *(self._reference(v) for v in (self.left, self.right) if isinstance(v, str)))

    def local_names(self):
        return tuple(name for value in self.references() if (name := local_cue_value(value)) is not None)

    def form_target(self):
        return self.name if local_cue_value(self.name) is not None else "var:" + self.name

    def scummc(self, expression, bounds):
        left, right = (expression(self._reference(value)) if isinstance(value, str) else str(value)
                       for value in (self.left, self.right))
        assignment = f"{expression(self.name)} = {left} {self.operator} {right};"
        if self.operator == "/" and isinstance(self.right, str):
            # A native zero division aborts; leave the target untouched.
            assignment = f"if ({right} != 0) {{ {assignment} }}"
        # Guard list positions before reading them, including the zero check.
        checks = " && ".join(dict.fromkeys(check for name in self.references() if (check := bounds(name))))
        return f"if ({checks}) {{ {assignment} }}" if checks else assignment
