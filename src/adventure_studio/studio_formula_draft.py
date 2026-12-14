"""Small view model for editing an existing native formula one part at a time."""
from .scumm_value_calculation import CALCULATION_OPERATORS

_OPERATOR_LABELS = {symbol: label for label, symbol in CALCULATION_OPERATORS}
_SYMBOLS = {"*": "×", "/": "÷", "-": "−"}


def formula_preview(expression):
    """Human-readable grouping, not a string that is parsed as author input."""
    if isinstance(expression, tuple):
        op, left, right = expression
        return f"({formula_preview(left)} {_SYMBOLS.get(op, op)} {formula_preview(right)})"
    if isinstance(expression, str):
        return f"„{expression}“"
    return str(expression)


def formula_part(expression, path=""):
    """Read the selected part. L/R encode the left/right operand internally."""
    for side in path:
        if not isinstance(expression, tuple) or side not in ("L", "R"):
            raise ValueError("Dieser Teil der Formel ist nicht mehr vorhanden.")
        expression = expression[1 if side == "L" else 2]
    return expression


def formula_parts(expression):
    """Whole result first, then its operands in the order they appear."""
    result = []

    def visit(part, path, label):
        summary = _OPERATOR_LABELS[part[0]] if isinstance(part, tuple) else formula_preview(part)
        result.append((f"{label}: {summary}", path))
        if isinstance(part, tuple):
            visit(part[1], path + "L", f"{label} › Links")
            visit(part[2], path + "R", f"{label} › Rechts")

    visit(expression, "", "Ergebnis")
    return result


def replace_formula_part(expression, path, part):
    """Leave other operands and grouping intact, including on an invalid path."""
    if not path:
        return part
    side, tail = path[0], path[1:]
    if not isinstance(expression, tuple) or side not in ("L", "R"):
        raise ValueError("Dieser Teil der Formel ist nicht mehr vorhanden.")
    operator, left, right = expression
    if side == "L":
        return operator, replace_formula_part(left, tail, part), right
    return operator, left, replace_formula_part(right, tail, part)
