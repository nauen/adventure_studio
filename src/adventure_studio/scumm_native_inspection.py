"""Small opt-in ScummVM test-session markers, separate from normal game exports."""

from collections import Counter
from dataclasses import dataclass, replace
import re

from .scumm_game_state_sample import game_state_expression, game_state_source_choices
from .scumm_room_notice import RoomNoticeStep, emit_room_notice

INSPECTION_SCRATCH = "ASInspectionValue"
CUE_RUNNING_PREFIX = "cue-running:"
_ACTOR_READERS = {
    "inspection-actor-x": ("Figur: Position X im eigenen Raum", "getObjectX"),
    "inspection-actor-y": ("Figur: Position Y im eigenen Raum", "getObjectY"),
    "inspection-actor-moving": ("Figur: in Bewegung", "isActorMoving"),
    "inspection-actor-room": ("Figur: aktueller Raum", "getActorRoom"),
}


def _recipe_observation(source):
    if isinstance(source, str):
        match = re.fullmatch(r"recipe-owner:((?:[A-Za-z][A-Za-z0-9_]*::)?[A-Za-z][A-Za-z0-9_]*)", source)
        return match[1] if match else None
    return None


def _actor_observation(source):
    if isinstance(source, str):
        kind, _, actor = source.partition(":")
        if kind in _ACTOR_READERS and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", actor):
            return kind, actor
    return None


def _observed_cue(source):
    if isinstance(source, str) and source.startswith(CUE_RUNNING_PREFIX):
        cue_id = source[len(CUE_RUNNING_PREFIX):]
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", cue_id):
            return cue_id
    return None


@dataclass(frozen=True)
class NativeInspectionPoint:
    """One typed numeric observation of a selected Studio interaction."""

    interaction: str
    variable: str
    marker: str
    caption: str | None = None
    pause: str = "after"
    room_names: tuple[str, ...] = ()

    def __post_init__(self):
        if not isinstance(self.interaction, str) or not self.interaction:
            raise ValueError("Für den Test einen vorhandenen Interaktionsablauf wählen.")
        if not isinstance(self.variable, str) or not (
            re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", self.variable)
            or game_state_expression(self.variable) is not None
            or _observed_cue(self.variable) is not None
            or _recipe_observation(self.variable) is not None
            or _actor_observation(self.variable) is not None
        ):
            raise ValueError("Für den Test einen vorhandenen Messwert wählen.")
        if not isinstance(self.marker, str) or not re.fullmatch(r"[a-z0-9]{12}", self.marker):
            raise ValueError("Der Testlauf braucht eine gültige Kennung.")
        if self.pause not in ("before", "after"):
            raise ValueError("Für den Test einen gültigen Zeitpunkt zum Anhalten wählen.")

    @property
    def reads_actor_room(self):
        return self.variable.startswith("inspection-actor-room:")

    @property
    def uses_scratch(self) -> bool:
        return (_recipe_observation(self.variable) is not None
                or _observed_cue(self.variable) is not None
                or _actor_observation(self.variable) is not None
                or game_state_expression(self.variable) is not None)

    def expression(self, cue_symbols=None) -> str | None:
        if item := _recipe_observation(self.variable):
            return f"(getObjectOwner({item}) == VAR_EGO)"
        if cue_id := _observed_cue(self.variable):
            symbol = (cue_symbols or {}).get(cue_id)
            if symbol is None:
                raise ValueError("Für den Test einen erreichbaren Hintergrundablauf wählen.")
            return f"isScriptRunning({symbol})"
        if observed := _actor_observation(self.variable):
            kind, actor = observed
            expression = f"{_ACTOR_READERS[kind][1]}({actor})"
            return f"({expression} != 0)" if kind == "inspection-actor-moving" else expression
        return game_state_expression(self.variable)

    def display_value(self, value: int) -> str:
        boolean = (_recipe_observation(self.variable) or _observed_cue(self.variable)
                   or self.variable.startswith("inspection-actor-moving:"))
        if self.reads_actor_room:
            if value == 0:
                return "in keinem Raum"
            return self.room_names[value - 1] if 1 <= value <= len(self.room_names) else "unbekannter Raum"
        if boolean and value in (0, 1):
            return "ja" if value else "nein"
        return str(value)

    def marker_commands(self, phase: str, indent: str, *, cue_symbols=None) -> str:
        if phase not in ("before", "after"):
            raise ValueError("Unbekannter Diagnosezeitpunkt.")
        # Identifiers are recognized by the normal ScummC numeric variable
        # substitution. No author text is interpreted as a compiler command.
        expression = self.expression(cue_symbols)
        symbol = f"ASGameVar_{self.variable}" if expression is None else INSPECTION_SCRATCH
        sample = "" if expression is None else f"{indent}{symbol} = {expression};\n"
        if self.reads_actor_room:
            if not self.room_names or any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name)
                                          for name in self.room_names):
                raise ValueError("Für die Raumbeobachtung fehlen gültige Projekträume.")
            # Translate the native number into a stable project-local ordinal.
            # The compiler/linker still resolves each project's real room ID.
            sample += (f"{indent}if ({symbol} != 0) {{\n"
                       + "".join(f"{indent}    {'if' if index == 1 else 'else if'} ({symbol} == {room}) {symbol} = {index};\n"
                                 for index, room in enumerate(self.room_names, 1))
                       + f"{indent}    else {symbol} = -1;\n{indent}}}\n")
        return (sample + f"{indent}dbgPrintBegin();\n"
                f'{indent}dbgPrint("AS-DIAG {self.marker} {phase} %i{{{symbol}}}");\n')

    def phase_commands(self, phase: str, label: str, palette, indent: str,
                       byte_for=None, *, cue_symbols=None) -> str:
        sample = self.marker_commands(phase, indent, cue_symbols=cue_symbols)
        if self.pause != phase:
            return sample
        return sample + emit_room_notice(
            RoomNoticeStep(label, presentation="modal"), indent, byte_for, palette=palette)

    def after_commands(self, label: str, palette, indent: str, byte_for=None, *, cue_symbols=None) -> str:
        return self.phase_commands("after", label, palette, indent, byte_for, cue_symbols=cue_symbols)


def inspection_value_choices(document, identity):
    from .scumm_project import available_room_cues, game_variable_names

    room_name = identity.split("|", 1)[0] if isinstance(identity, str) else None
    cues = available_room_cues(document.room_cues, room_name) if room_name else ()
    duplicates = Counter(cue.label for cue in cues)
    cue_choices = tuple(
        ("Ablauf läuft: " + cue.label + (
            f" ({cue.room}, spielweit)" if cue.scope == "game" else f" ({cue.room})"
        ) if duplicates[cue.label] > 1 else "Ablauf läuft: " + cue.label,
         CUE_RUNNING_PREFIX + cue.id)
        for cue in cues
    )
    return (
        *((value, value) for value in game_variable_names(document)),
        *game_state_source_choices(document, room_name, actor_motion=False),
        *((f"{label}: {actor.display_name or actor.id}", f"{kind}:{actor.id}")
          for actor in document.actors for kind, (label, _) in _ACTOR_READERS.items()),
        *cue_choices,
    )


def diagnostic_boot_value(document, option, native_inspection):
    """Validate an optional launch preset against the real project globals."""
    if option is None:
        return None
    if native_inspection is None:
        raise ValueError("Ein vorbereiteter Startwert gehört nur ins separate Testspiel.")
    from .scumm_project import game_variable_names

    if (not isinstance(option, tuple) or len(option) != 2 or not isinstance(option[0], str)
            or option[0] not in game_variable_names(document)):
        raise ValueError("Für den Teststart einen vorhandenen Spielwert wählen.")
    name, value = option
    if type(value) is not int or not -32768 <= value <= 32767:
        raise ValueError("Der Teststartwert muss eine ganze Zahl zwischen −32768 und 32767 sein.")
    return name, value


def inject_diagnostic_boot_value(source, room, variable):
    if variable is None:
        return source
    from .scumm_project import game_variable_symbol

    marker = f"startRoom({room});"
    main = "script main (int bootParam) {"
    prefix, delimiter, suffix = source.partition(main)
    if not delimiter or suffix.count(marker) != 1 or source.count(main) != 1:
        raise ValueError("Der native Startpunkt für den Testwert ist nicht eindeutig.")
    assignment = f"{game_variable_symbol(variable)} = bootParam;\n        "
    return prefix + delimiter + suffix.replace(marker, assignment + marker, 1)


def inspection_points(point):
    from .scumm_inspection_watches import NativeInspectionWatches

    if isinstance(point, NativeInspectionWatches):
        return point.points
    if isinstance(point, NativeInspectionPoint):
        return (point,)
    raise ValueError("Für die Diagnose einen gespeicherten Spielwert wählen.")


def name_inspection_rooms(document, inspection):
    """Use one project room order for the generated test and its imported log."""
    from .scumm_inspection_watches import NativeInspectionWatches

    def name(watch):
        return replace(watch, room_names=tuple(room.name for room in document.rooms)) if watch.reads_actor_room else watch

    if isinstance(inspection, NativeInspectionWatches):
        return NativeInspectionWatches(tuple(name(watch) for watch in inspection.points))
    return name(inspection)


def bind_inspection_point(document, sequences, point):
    """Resolve the same editing identity the Studio shows, not a bytecode ID."""
    from .studio_sequences import _identity

    points = inspection_points(point)
    allowed = {value for _, value in inspection_value_choices(document, point.interaction)}
    if any(watch.variable not in allowed for watch in points):
        raise ValueError("Für die Diagnose einen vorhandenen Spielwert oder Spielzustand wählen.")
    matched = [sequence for sequence in sequences
               if not sequence.story_generated and _identity(sequence) == point.interaction]
    if len(matched) != 1:
        raise ValueError("Der gewählte Interaktionsablauf ist nicht mehr eindeutig vorhanden.")
    sequence = matched[0]
    room = next(item for item in document.rooms if item.name == sequence.room)
    hotspot = next(item for item in room.hotspots if item.id == sequence.hotspot_id)
    return sequence, name_inspection_rooms(document, point), f"Testpunkt: {room.name} / {hotspot.label or hotspot.id}"


def declare_inspection_rooms(source: str, header: str, native_inspection) -> str:
    """Declare watch targets not already needed by the authored room's scripts."""
    sequence, watch, _ = native_inspection
    names = next((point.room_names for point in inspection_points(watch) if point.reads_actor_room), ())
    if not names:
        return source
    declarations = set(re.findall(r"^\s*room\s+([A-Za-z][A-Za-z0-9_]*)\s*;", header + "\n" + source, re.M))
    extra = "".join(f"room {name};\n" for name in names if name != sequence.room and name not in declarations)
    if not extra:
        return source
    marker = f"room {sequence.room} {{"
    if source.count(marker) != 1:
        raise ValueError("Der Quellraum für die Beobachtung ist nicht eindeutig.")
    return source.replace(marker, extra + marker, 1)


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
