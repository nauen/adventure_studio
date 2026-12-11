"""One native dispatch for a saved game value, with no case fall-through."""
from dataclasses import dataclass, replace
import re

from .scumm_cue_condition import CueComparison


CASES_CUE_KIND = "Nach Spielwert verzweigen"


def cue_cases_from_form(name, text, previous=None):
    if not isinstance(text, str):
        raise ValueError("Für jeden Fall eine ganze Zahl eingeben.")
    tokens = [part.strip() for part in text.split(",")] if text.strip() else []
    if any(not re.fullmatch(r"[+-]?[0-9]+", token) for token in tokens):
        raise ValueError("Fallwerte als ganze Zahlen eingeben, getrennt durch Kommas.")
    values = tuple(int(token) for token in tokens)
    existing = {case.value: case for case in previous.cases} if isinstance(previous, CueCases) else {}
    if any(case.steps and key not in values for key, case in existing.items()):
        raise ValueError("Entferne zuerst die Aktionen aus dem Fall, den du löschen willst.")
    return CueCases(name, tuple(existing.get(value, CueCase(value, ())) for value in values),
                    previous.otherwise if isinstance(previous, CueCases) else ())


@dataclass(frozen=True)
class CueCase:
    value: int
    steps: tuple

    def __post_init__(self):
        if type(self.value) is not int or not -32768 <= self.value <= 32767:
            raise ValueError("Für einen Fall einen ganzzahligen SCUMM-Wert wählen.")
        if not isinstance(self.steps, tuple):
            raise ValueError("Für einen Fall eine geordnete Schrittliste wählen.")


@dataclass(frozen=True)
class CueCases:
    name: str
    cases: tuple[CueCase, ...]
    otherwise: tuple = ()

    def __post_init__(self):
        # Reuse the same game variable validation as the existing branch step.
        CueComparison(self.name, "==", 0)
        if not isinstance(self.cases, tuple) or not all(isinstance(case, CueCase) for case in self.cases):
            raise ValueError("Für die Fallauswahl eine geordnete Fallliste wählen.")
        if len({case.value for case in self.cases}) != len(self.cases):
            raise ValueError("Jeder Spielwert darf in der Fallauswahl nur einmal vorkommen.")
        if not isinstance(self.otherwise, tuple):
            raise ValueError("Für den Sonst-Fall eine geordnete Schrittliste wählen.")

    def arm_lists(self):
        return (*((f"case={case.value}", f"Bei {case.value}", case.steps) for case in self.cases),
                ("otherwise", "Sonst", self.otherwise))

    def edit_arm(self, arm, edit):
        if arm == "otherwise":
            return replace(self, otherwise=edit(self.otherwise))
        for index, case in enumerate(self.cases):
            if arm == f"case={case.value}":
                changed = replace(case, steps=edit(case.steps))
                return replace(self, cases=(*self.cases[:index], changed, *self.cases[index + 1:]))
        raise ValueError("Wähle einen vorhandenen Fall.")

    def scummc(self, native_symbol, emit_steps, indent):
        """Delegate normal case actions to the existing step emitter."""
        if not self.cases:
            return emit_steps(self.otherwise, indent) if self.otherwise else ""
        labels, body = indent + "    ", indent + "        "
        lines = [f"{indent}switch ({native_symbol(self.name)}) {{\n"]
        for case in self.cases:
            lines.append(f"{labels}case {case.value}:\n")
            if case.steps:
                lines.append(emit_steps(case.steps, body))
            # An empty *matching* case also skips the default.
            lines.append(f"{body}break;\n")
        if self.otherwise:
            lines.append(f"{labels}default:\n")
            lines.append(emit_steps(self.otherwise, body))
        return "".join((*lines, f"{indent}}}\n"))
