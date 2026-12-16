"""Typed room lighting operations for the stock SCUMM v6 DOS palette."""
from dataclasses import dataclass


def _range(value, limit, label):
    if type(value) is not int or not 0 <= value <= limit:
        raise ValueError(f"{label} muss eine ganze Zahl von 0 bis {limit} sein.")
    return value


@dataclass(frozen=True)
class RoomColor:
    index: int
    red: int
    green: int
    blue: int

    def __post_init__(self):
        _range(self.index, 255, "Palettenplatz")
        for value in (self.red, self.green, self.blue):
            _range(value, 255, "Farbkanal")

    @property
    def rgb(self):
        return self.red, self.green, self.blue


@dataclass(frozen=True)
class RoomLight:
    first: int
    last: int
    red: int
    green: int
    blue: int

    def __post_init__(self):
        _range(self.first, 255, "Erster Palettenplatz")
        _range(self.last, 255, "Letzter Palettenplatz")
        if self.first > self.last:
            raise ValueError("Der letzte Palettenplatz darf nicht vor dem ersten liegen.")
        for value in (self.red, self.green, self.blue):
            _range(value, 32767, "Lichtfaktor")

    @property
    def rgb(self):
        return self.red, self.green, self.blue


@dataclass(frozen=True)
class RoomPaletteTransfer:
    operation: str
    source: int
    target: int

    def __post_init__(self):
        if self.operation not in ("copy", "swap"):
            raise ValueError("Unbekannte Aktion für zwei Palettenplätze.")
        _range(self.source, 255, "Erster Palettenplatz")
        _range(self.target, 255, "Zweiter Palettenplatz")


def palette_action_scummc(action):
    if isinstance(action, RoomColor):
        return f"setRoomColor({action.red},{action.green},{action.blue},{action.index});"
    if isinstance(action, RoomLight):
        if action.red == action.green == action.blue:
            return f"setRoomIntensity({action.red},{action.first},{action.last});"
        return (f"setRoomRGBIntensity({action.red},{action.green},{action.blue},"
                f"{action.first},{action.last});")
    if isinstance(action, RoomPaletteTransfer):
        command = "copyColor" if action.operation == "copy" else "swapColors"
        return f"{command}({action.source},{action.target});"
    raise TypeError("Unbekannte native Palettenaktion.")


def apply_palette_action(original, current, action):
    """Match stock classic v6: intensity reads the room's original palette."""
    # limit: native: classic v6 indexed palettes address 256 colors with one byte.
    if len(original) > 256 or len(current) > 256:
        raise ValueError("Die native Palette hat höchstens 256 Plätze.")
    base = (*original, *((0, 0, 0),) * (256 - len(original)))
    colors = [*current, *((0, 0, 0),) * (256 - len(current))]
    if isinstance(action, RoomColor):
        colors[action.index] = action.rgb
    elif isinstance(action, RoomLight):
        for index in range(action.first, action.last+1):
            # Classic DOS v6 limits an intensity result to 252 per channel.
            colors[index] = tuple(min(252, value * factor // 255)
                                  for value, factor in zip(base[index], action.rgb))
    elif isinstance(action, RoomPaletteTransfer):
        source, target = action.source, action.target
        if action.operation == "swap":
            colors[source], colors[target] = colors[target], colors[source]
        else:
            colors[target] = colors[source]
    else:
        raise TypeError("Unbekannte native Palettenaktion.")
    return tuple(colors)
