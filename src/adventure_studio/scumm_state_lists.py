"""Named authoring data for native SCUMM v6 puzzle arrays."""
from dataclasses import dataclass
import re


_ID = r"[A-Za-z][A-Za-z0-9_]*"
# dimInt takes a signed word maximum index, not a length.
_MAX_WORD_LIST_LENGTH = 32768
SHUFFLE_STATE_LIST_KIND = "Werteliste mischen"


def state_list_symbol(identifier: str) -> str:
    if not isinstance(identifier, str) or re.fullmatch(_ID, identifier) is None:
        raise ValueError("Eine Werteliste braucht eine gültige ASCII-ID.")
    return "ASStateList_" + identifier


@dataclass(frozen=True)
class StateList:
    id: str
    label: str
    values: tuple[int, ...]
    byte_storage: bool = False

    def __post_init__(self):
        state_list_symbol(self.id)
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Eine Werteliste braucht einen Namen.")
        if type(self.byte_storage) is not bool:
            raise ValueError("Das Speicherformat der Werteliste ist ungültig.")
        low, high = (0, 255) if self.byte_storage else (-32768, 32767)
        if (not isinstance(self.values, tuple) or not 1 <= len(self.values) <= _MAX_WORD_LIST_LENGTH
                or any(type(value) is not int or not low <= value <= high for value in self.values)):
            raise ValueError(f"Eine Werteliste braucht 1 bis 32768 ganze SCUMM-Werte von {low} bis {high}.")


@dataclass(frozen=True)
class ShuffleStateListStep:
    list_id: str
    first: int
    last: int

    def __post_init__(self):
        state_list_symbol(self.list_id)
        if (type(self.first) is not int or type(self.last) is not int
                or not 1 <= self.first <= self.last <= _MAX_WORD_LIST_LENGTH):
            raise ValueError("Gültige Listenplätze von Anfang bis Ende wählen.")

    def scummc(self):
        return f"shuffle({state_list_symbol(self.list_id)},{self.first-1},{self.last-1});"


def state_list_cell(reference: str) -> tuple[str, int] | None:
    """Decode an internal typed selector into an ID and a zero-based index."""
    if not isinstance(reference, str) or not reference.startswith("cell:"):
        return None
    match = re.fullmatch(rf"cell:({_ID}):([1-9][0-9]{{0,4}})", reference)
    if match is None:
        raise ValueError("Die Werteliste braucht einen gültigen Listenplatz.")
    return match[1], int(match[2]) - 1


def dynamic_state_list_cell(reference: str) -> tuple[str, str] | None:
    """Decode a list slot selected by a signed game variable at runtime."""
    if not isinstance(reference, str) or not reference.startswith("cellvar:"):
        return None
    match = re.fullmatch(rf"cellvar:({_ID}):([A-Za-z][A-Za-z0-9_]{{0,31}})", reference)
    if match is None:
        raise ValueError("Die Werteliste braucht eine gültige Spielvariable für den Listenplatz.")
    return match[1], match[2]


def inject_state_lists(source, header, start_room, state_lists):
    """Allocate and initialize permanent lists at native new-game startup."""
    if not state_lists:
        return source, header
    entry = f"        startRoom({start_room});\n"
    if source.count(entry) != 1:
        raise ValueError("Kein eindeutiger Spielstart für die Wertelisten.")
    blocks = []
    for item in state_lists:
        symbol = state_list_symbol(item.id)
        if re.search(rf"\b{symbol}\b", header) or re.search(rf"\b{symbol}\b", source):
            raise ValueError(f"Werteliste kollidiert mit einer bestehenden Ressource: {item.id}")
        header += f"\nint* {symbol};\n"
        dimension = "dimChar" if item.byte_storage else "dimInt"
        blocks.append(f"        {dimension}({symbol},{len(item.values)-1});\n")
        blocks.extend(f"        {symbol}[{i}] = {value};\n" for i, value in enumerate(item.values))
    return source.replace(entry, "".join(blocks) + entry, 1), header


def state_cell_label(name, labels=None):
    from .scumm_state_grid import dynamic_grid_cell, state_grid_cell

    if live := dynamic_grid_cell(name):
        key, row, column = live
        label = (labels or {}).get(f"grid:{key}", key)
        a = f"aus {row}" if isinstance(row, str) else row
        b = f"aus {column}" if isinstance(column, str) else column
        return f"{label} · Zeile {a}, Spalte {b}"
    grid = state_grid_cell(name)
    if grid is not None:
        key, row, column = grid
        return f"{(labels or {}).get(f'grid:{key}', key)} · Zeile {row+1}, Spalte {column+1}"
    cell = state_list_cell(name)
    dynamic = dynamic_state_list_cell(name)
    if dynamic is not None:
        key, variable = dynamic
        return f"{(labels or {}).get(key, key)} · Platz aus {variable}"
    if cell is None:
        return None
    label = (labels or {}).get(cell[0], cell[0])
    return f"{label} · Platz {cell[1] + 1}"


def state_value_choices(state_lists, variables=()):
    return [
        *[(f"Werteliste: {item.label} · Platz aus {variable}", f"var:cellvar:{item.id}:{variable}")
          for item in state_lists for variable in variables],
        *[(f"Werteliste: {item.label} · Platz {i}", f"var:cell:{item.id}:{i}")
          for item in state_lists for i in range(1, len(item.values) + 1)],
    ]
