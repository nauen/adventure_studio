"""Reevaluate ordinary puzzle state at a point in a running background cue."""
from dataclasses import dataclass
import re

CONTINUE_CUE_KIND = "Ablauf nur fortsetzen, wenn"
COMPARISONS = (("gleich", "=="), ("ungleich", "!="),
               ("kleiner als", "<"), ("höchstens", "<="),
               ("größer als", ">"), ("mindestens", ">="))
OPERATORS = frozenset(key for _, key in COMPARISONS)


def _identifier(name):
    return isinstance(name, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", name) is not None


@dataclass(frozen=True)
class ContinueCueIf:
    name: str
    operator: str
    value: int | str

    def __post_init__(self):
        if not _identifier(self.name):
            raise ValueError("Für die Bedingung einen vorhandenen Spielwert wählen.")
        if not isinstance(self.operator, str) or self.operator not in OPERATORS:
            raise ValueError("Einen gültigen Vergleich für den Ablauf wählen.")
        if not (type(self.value) is int and -32768 <= self.value <= 32767 or _identifier(self.value)):
            raise ValueError("Einen darstellbaren SCUMM-Wert oder einen zweiten Spielwert wählen.")

    def scummc(self, native_symbol):
        """A false check ends only this invocation, without cancel hooks."""
        lhs = native_symbol(self.name)
        rhs = native_symbol(self.value) if isinstance(self.value, str) else self.value
        return f"unless ({lhs} {self.operator} {rhs}) return;"


def cue_call_values(inputs, bindings):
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
                isinstance(value, str) and value.startswith("var:") and _identifier(value[4:])):
            raise ValueError("Der Startwert braucht einen SCUMM-Wert oder einen vorhandenen Spielwert.")
        overrides[name] = value
    return tuple(overrides.get(name, f"var:{name}") for name in inputs)
