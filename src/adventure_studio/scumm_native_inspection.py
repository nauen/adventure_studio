"""Small opt-in ScummVM test-session markers, separate from normal game exports."""

from dataclasses import dataclass
import re

from .scumm_room_notice import RoomNoticeStep, emit_room_notice

INSPECTION_SCRATCH = "ASInspectionValue"
_OBJECT_STATE = "object-state:"
_INVENTORY_COUNT = "inventory-count:"
_RESOURCE = r"[A-Za-z][A-Za-z0-9_]*"


@dataclass(frozen=True)
class NativeInspectionPoint:
    """One typed numeric observation of a selected Studio interaction."""

    interaction: str
    variable: str
    marker: str
    caption: str | None = None

    def __post_init__(self):
        if not isinstance(self.interaction, str) or not self.interaction:
            raise ValueError("Für den Test einen vorhandenen Interaktionsablauf wählen.")
        if not isinstance(self.variable, str) or not (
            re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", self.variable)
            or re.fullmatch(rf"(?:{_OBJECT_STATE}|{_INVENTORY_COUNT}){_RESOURCE}", self.variable)
        ):
            raise ValueError("Für den Test einen vorhandenen Messwert wählen.")
        if not isinstance(self.marker, str) or not re.fullmatch(r"[a-z0-9]{12}", self.marker):
            raise ValueError("Der Testlauf braucht eine gültige Kennung.")

    def expression(self) -> str | None:
        if self.variable.startswith(_OBJECT_STATE):
            return f"getObjectState({self.variable.removeprefix(_OBJECT_STATE)})"
        if self.variable.startswith(_INVENTORY_COUNT):
            owner = self.variable.removeprefix(_INVENTORY_COUNT)
            return f"getInventoryCount({owner})"
        return None

    def marker_commands(self, phase: str, indent: str) -> str:
        if phase not in ("before", "after"):
            raise ValueError("Unbekannter Diagnosezeitpunkt.")
        # Identifiers are recognized by the normal ScummC numeric variable
        # substitution. No author text is interpreted as a compiler command.
        expression = self.expression()
        symbol = f"ASGameVar_{self.variable}" if expression is None else INSPECTION_SCRATCH
        sample = "" if expression is None else f"{indent}{symbol} = {expression};\n"
        return (sample + f"{indent}dbgPrintBegin();\n"
                f'{indent}dbgPrint("AS-DIAG {self.marker} {phase} %i{{{symbol}}}");\n')

    def after_commands(self, label: str, palette, indent: str, byte_for=None) -> str:
        # The existing native banner handles normal continuation, palette,
        # localized authored text and percent conversion. It is not a debug
        # console and does not ask the player to enter a native identifier.
        step = RoomNoticeStep(label, presentation="modal")
        return self.marker_commands("after", indent) + emit_room_notice(step, indent, byte_for, palette=palette)


def inspection_value_choices(document, identity):
    from .scumm_project import game_variable_names

    room_name = identity.split("|", 1)[0] if isinstance(identity, str) else None
    room = next((area for area in document.rooms if area.name == room_name), None)
    return (
        *((value, value) for value in game_variable_names(document)),
        *((f"Objektzustand: {item.label or item.id}", _OBJECT_STATE + item.id)
          for item in (() if room is None else room.hotspots) if re.fullmatch(_RESOURCE, item.id)),
        *((f"Inventaranzahl: {actor.display_name or actor.id}", _INVENTORY_COUNT + actor.id)
          for actor in document.actors),
    )


def bind_inspection_point(document, sequences, point):
    """Resolve the same editing identity the Studio shows, not a bytecode ID."""
    from .studio_sequences import _identity

    if not isinstance(point, NativeInspectionPoint):
        raise ValueError("Für die Diagnose einen gespeicherten Spielwert wählen.")
    if point.variable not in {value for _, value in inspection_value_choices(document, point.interaction)}:
        raise ValueError("Für die Diagnose einen vorhandenen Spielwert oder Raumzustand wählen.")
    matched = [sequence for sequence in sequences
               if not sequence.story_generated and _identity(sequence) == point.interaction]
    if len(matched) != 1:
        raise ValueError("Der gewählte Interaktionsablauf ist nicht mehr eindeutig vorhanden.")
    sequence = matched[0]
    room = next(item for item in document.rooms if item.name == sequence.room)
    hotspot = next(item for item in room.hotspots if item.id == sequence.hotspot_id)
    return sequence, point, f"Testpunkt: {room.name} / {hotspot.label or hotspot.id}"


def inspection_value_pairs(lines, point: NativeInspectionPoint) -> tuple[tuple[int, int], ...]:
    """Read any number of complete measurements of this selected test point."""
    prefix = f"DEBUG: AS-DIAG {point.marker} "
    measurements = []
    before = None
    for line in lines:
        if prefix not in line:
            continue
        event = line.split(prefix, 1)[1].rstrip("\r\n")
        match = re.fullmatch(r"(before|after) (-?(?:0|[1-9][0-9]{0,9}))", event)
        if not match:
            raise ValueError("Das Testprotokoll enthält einen ungültigen Messwert.")
        value = int(match[2])
        if not -(2**31) <= value < 2**31:
            raise ValueError("Der Messwert passt nicht zum nativen Spielwert.")
        if match[1] == "before" and before is None:
            before = value
        elif match[1] == "after" and before is not None:
            measurements.append((before, value))
            before = None
        else:
            raise ValueError("Die Messpunkte im Testprotokoll stehen nicht in der erwarteten Reihenfolge.")
    if not measurements:
        raise ValueError("Im Protokoll wurde kein vollständiger Messpunkt dieses Testspiels gefunden.")
    return tuple(measurements)
