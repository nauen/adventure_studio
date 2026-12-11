"""One native calculation between two ordinary game-value operands."""
from dataclasses import dataclass

from .scumm_membership import ChoiceValue, membership_values


CALCULATION_OPERATORS = (("Addieren", "+"), ("Subtrahieren", "-"),
                         ("Multiplizieren", "*"), ("Ganzzahlig teilen", "/"))


@dataclass(frozen=True)
class CalculateGameValueStep:
    name: str
    left: ChoiceValue
    operator: str
    right: ChoiceValue

    def __post_init__(self):
        if self.operator not in (code for _, code in CALCULATION_OPERATORS):
            raise ValueError("Eine Rechenart wählen.")
        values = membership_values((self.left, self.right))
        if "var:" in values:
            raise ValueError("Einen vorhandenen Spielwert als Eingabe wählen.")
        if self.operator == "/" and self.right == 0:
            raise ValueError("Der feste Teiler darf nicht null sein.")

    def scummc(self, expression, bounds):
        left, right = (expression(value[4:]) if isinstance(value, str) else str(value)
                       for value in (self.left, self.right))
        assignment = f"{expression(self.name)} = {left} {self.operator} {right};"
        if self.operator == "/" and isinstance(self.right, str):
            # A native zero division aborts; leave the target untouched.
            assignment = f"if ({right} != 0) {{ {assignment} }}"
        names = (self.name, *(v[4:] for v in (self.left, self.right) if isinstance(v, str)))
        # Guard list positions before reading them, including the zero check.
        checks = " && ".join(dict.fromkeys(check for name in names if (check := bounds(name))))
        return f"if ({checks}) {{ {assignment} }}" if checks else assignment
