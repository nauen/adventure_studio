"""Classic two-dimensional puzzle values, addressed by stable coordinates."""

from dataclasses import dataclass
import re

_GRID_ID = r"[A-Za-z][A-Za-z0-9_]*"
_COORD = r"[1-9][0-9]{0,4}"
_MAX_AXIS = 32768  # each inclusive last index is a signed ScummC word


def state_grid_symbol(identifier):
    if not isinstance(identifier, str) or re.fullmatch(_GRID_ID, identifier) is None:
        raise ValueError("Eine Wertetabelle braucht eine gültige ASCII-ID.")
    return "ASStateGrid_" + identifier


def state_grid_cell(value):
    """Decode a normal editor's one-based row and column, independent of width."""
    if not isinstance(value, str) or not value.startswith("grid:"):
        return None
    match = re.fullmatch(rf"grid:({_GRID_ID}):({_COORD}):({_COORD})", value)
    if match is None:
        raise ValueError("Wähle Zeile und Spalte einer vorhandenen Wertetabelle.")
    identifier, row, column = match.groups()
    row, column = int(row), int(column)
    if row > _MAX_AXIS or column > _MAX_AXIS:
        raise ValueError("Zeile und Spalte müssen als SCUMM-Wert darstellbar sein.")
    return identifier, row - 1, column - 1


def dynamic_grid_cell(reference):
    """Decode a named table with independently selected one-based axes."""
    if not isinstance(reference, str) or not reference.startswith("gridvar:"):
        return None
    variable = r"[A-Za-z][A-Za-z0-9_]{0,31}"
    axis = rf"(?:{_COORD}|{variable})"
    match = re.fullmatch(rf"gridvar:({_GRID_ID}):({axis}):({axis})", reference)
    if match is None:
        raise ValueError("Für Zeile und Spalte eine feste Position oder einen Spielwert wählen.")
    key, *axes = match.groups()
    parsed = tuple(int(value) if value.isdigit() else value for value in axes)
    if all(type(index) is int for index in parsed) or any(
            type(index) is int and index > _MAX_AXIS for index in parsed):
        raise ValueError("Mindestens eine Tabellenachse braucht einen Spielwert; feste Positionen müssen gültig sein.")
    return key, *parsed


def dynamic_grid_reference(key, row, column):
    state_grid_symbol(key)
    tag = "grid" if type(row) is int and type(column) is int else "gridvar"
    token = f"{tag}:{key}:{row}:{column}"
    (state_grid_cell if tag == "grid" else dynamic_grid_cell)(token)
    return token


@dataclass(frozen=True)
class StateGrid:
    id: str
    label: str
    values: tuple[tuple[int, ...], ...]
    byte_storage: bool = False

    def __post_init__(self):
        state_grid_symbol(self.id)
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Eine Wertetabelle braucht einen Namen.")
        if (not isinstance(self.values, tuple) or not 1 <= len(self.values) <= _MAX_AXIS
                or not isinstance(self.values[0], tuple) or not 1 <= len(self.values[0]) <= _MAX_AXIS):
            raise ValueError("Eine Wertetabelle braucht gültige Zeilen und Spalten.")
        if type(self.byte_storage) is not bool:
            raise ValueError("Das Speicherformat der Wertetabelle ist ungültig.")
        low, high = (0, 255) if self.byte_storage else (-32768, 32767)
        width = len(self.values[0])
        # The classic engine calculates byte size in a signed int (six-byte header).
        if len(self.values) * width * (1 if self.byte_storage else 2) + 6 > (1 << 31) - 1:
            raise ValueError("Die Wertetabelle passt nicht in eine native SCUMM-Ressource.")
        if any(not isinstance(row, tuple) or len(row) != width or
               any(type(value) is not int or not low <= value <= high for value in row)
               for row in self.values):
            raise ValueError(f"Alle Zeilen brauchen gleich viele ganze SCUMM-Werte von {low} bis {high}.")

    def scummc(self):
        symbol = state_grid_symbol(self.id)
        dimension = "dimChar2" if self.byte_storage else "dimInt2"
        return (f"{dimension}({symbol},{len(self.values)-1},{len(self.values[0])-1});", *(
            f"{symbol}[{row},{column}] = {value};"
            for row, values in enumerate(self.values) for column, value in enumerate(values) if value != 0
        ))


def inject_state_grids(source, header, start_room, grids):
    if not grids:
        return source, header
    entry = f"        startRoom({start_room});\n"
    if source.count(entry) != 1:
        raise ValueError("Kein eindeutiger Spielstart für die Wertetabellen.")
    commands = []
    for grid in grids:
        symbol = state_grid_symbol(grid.id)
        if re.search(rf"\b{symbol}\b", header) or re.search(rf"\b{symbol}\b", source):
            raise ValueError(f"Wertetabelle kollidiert mit einer bestehenden Ressource: {grid.id}")
        header += f"\nint* {symbol};\n"
        commands.extend(f"        {line}\n" for line in grid.scummc())
    return source.replace(entry, "".join(commands) + entry, 1), header


def grid_value_choices(grids):
    return [(f"Wertetabelle: {item.label} · Zeile {row}, Spalte {column}",
             f"var:grid:{item.id}:{row}:{column}")
            for item in grids for row, values in enumerate(item.values, 1)
            for column in range(1, len(values) + 1)]
