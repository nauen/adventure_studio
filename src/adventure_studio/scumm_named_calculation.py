"""Non-waiting native calculation definitions; no project or UI dependencies."""
from dataclasses import dataclass
import re
from unicodedata import category, normalize

from .scumm_cue_local_layout import LOCAL_COUNT
from .scumm_value_calculation import CALCULATION_OPERATORS

_OPERATORS = frozenset(operator for _, operator in CALCULATION_OPERATORS)
_BOOTSTRAP_START = re.compile(r"^    script main[ \t]*\(", re.M)


def calculation_symbol(identifier):
    if not isinstance(identifier, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", identifier) is None:
        raise ValueError("Eine Berechnung braucht eine gültige ID.")
    return "ASCalculation_" + identifier


def _word(value):
    return type(value) is int and -32768 <= value <= 32767


def _label(value, message):
    if not isinstance(value, str):
        raise ValueError(message)
    value = normalize("NFC", value.strip())
    if not value or any(category(char) in ("Cc", "Cs") for char in value):
        raise ValueError(message)
    return value


def _compile_expression(expression, arguments, divisors):
    if _word(expression):
        return str(expression)
    if isinstance(expression, str) and expression in arguments:
        return arguments[expression]
    if not isinstance(expression, tuple) or len(expression) != 3:
        raise ValueError("Eine Rechenformel braucht eine ganze Zahl, eine Eingabe oder zwei verknüpfte Werte.")
    operator, left, right = expression
    if not isinstance(operator, str) or operator not in _OPERATORS:
        raise ValueError("Bitte eine gültige Rechenart wählen.")
    left_code = _compile_expression(left, arguments, divisors)
    right_code = _compile_expression(right, arguments, divisors)
    if operator == "/":
        if type(right) is int and right == 0:
            raise ValueError("Der feste Teiler darf nicht null sein.")
        if type(right) is not int:
            # Child divisors have already been collected. Keep them ahead of
            # this check so no condition evaluates an unsafe subexpression.
            divisors.append(right_code)
    return f"({left_code} {operator} {right_code})"


@dataclass(frozen=True)
class NamedCalculation:
    id: str
    label: str
    inputs: tuple[str, ...]
    expression: int | str | tuple
    zero_divisor_result: int | None = None

    def __post_init__(self):
        calculation_symbol(self.id)
        object.__setattr__(self, "label", _label(self.label, "Bitte die Berechnung benennen."))
        if not isinstance(self.inputs, tuple) or len(self.inputs) > LOCAL_COUNT:
            raise ValueError(f"Eine native Berechnung hat höchstens {LOCAL_COUNT} Eingaben.")
        inputs = tuple(_label(value, "Bitte jede Eingabe benennen.") for value in self.inputs)
        if len({value.casefold() for value in inputs}) != len(inputs):
            raise ValueError("Eingaben brauchen unterschiedliche Namen.")
        object.__setattr__(self, "inputs", inputs)
        if self.zero_divisor_result is not None and not _word(self.zero_divisor_result):
            raise ValueError("Das Ergebnis bei einem Nullteiler muss eine darstellbare ganze Zahl sein.")
        self._native_formula()

    def _parameters(self):
        return {name: f"ASCalculationInput{index}" for index, name in enumerate(self.inputs)}

    def _native_formula(self):
        denominators = []
        formula = _compile_expression(self.expression, self._parameters(), denominators)
        if denominators and self.zero_divisor_result is None:
            raise ValueError("Bitte ein Ergebnis für den Fall angeben, dass der Teiler null ist.")
        return formula, tuple(dict.fromkeys(denominators))

    def scummc(self):
        formula, denominators = self._native_formula()
        parameters = ", ".join(f"int {key}" for key in self._parameters().values())
        guards = "".join(f"        if ({value} == 0) {{ VAR_RETURN = {self.zero_divisor_result}; return; }}\n"
                         for value in denominators)
        # Work with the compiler's declared, relocated VAR_RETURN symbol.
        # An implicit 'return value' alone may not reserve slot 254 in sld.
        return (f"    script {calculation_symbol(self.id)}({parameters}) {{\n"
                f"{guards}        VAR_RETURN = {formula};\n        return;\n    }}\n\n")


def install_named_calculations(source, header, calculations):
    if not calculations:
        return source, header
    entries = tuple(_BOOTSTRAP_START.finditer(source))
    if len(entries) != 1:
        raise ValueError("Keine eindeutige Startvorlage für die Spielwert-Berechnung.")
    if len({calculation.id for calculation in calculations}) != len(calculations):
        raise ValueError("Berechnungen brauchen unterschiedliche IDs.")
    for calculation in calculations:
        symbol = calculation_symbol(calculation.id)
        if re.search(rf"\b{symbol}\b", source) or re.search(rf"\b{symbol}\b", header):
            raise ValueError(f"Der Name der nativen Berechnung ist schon vergeben: {calculation.id}")
        header += f"\nscript ResRoom::{symbol};\n"
    position = entries[0].start()
    return source[:position] + "".join(item.scummc() for item in calculations) + source[position:], header


@dataclass(frozen=True)
class CalculateWithNamedFormula:
    """Assign the immediate return value to an existing native game value."""
    calculation_id: str
    target: str
    arguments: tuple[int | str, ...]

    def __post_init__(self):
        calculation_symbol(self.calculation_id)
        if not isinstance(self.target, str) or not self.target:
            raise ValueError("Bitte einen Ziel-Spielwert wählen.")
        if not isinstance(self.arguments, tuple) or len(self.arguments) > LOCAL_COUNT:
            raise ValueError("Bitte die Eingaben der Berechnung in der angezeigten Reihenfolge belegen.")
        for value in self.arguments:
            if not (_word(value) or isinstance(value, str) and value.startswith("var:") and value[4:]):
                raise ValueError("Jede Eingabe braucht eine feste ganze Zahl oder einen gewählten Spielwert.")

    def references(self):
        return (self.target, *(value[4:] for value in self.arguments if isinstance(value, str)))

    def validate_definition(self, definitions):
        formula = definitions.get(self.calculation_id)
        if formula is None:
            raise ValueError("Die gewählte Berechnung ist nicht mehr im Projekt vorhanden.")
        if len(self.arguments) != len(formula.inputs):
            raise ValueError("Bitte jede Eingabe der gewählten Berechnung belegen.")

    def scummc(self, expression, bounds):
        operands = ",".join(expression(value[4:]) if isinstance(value, str) else str(value)
                            for value in self.arguments)
        symbol = f"ResRoom::{calculation_symbol(self.calculation_id)}"
        assign = f"{expression(self.target)} = {symbol}({operands});"
        checks = " && ".join(dict.fromkeys(check for ref in self.references() if (check := bounds(ref))))
        return f"if ({checks}) {{ {assign} }}" if checks else assign
