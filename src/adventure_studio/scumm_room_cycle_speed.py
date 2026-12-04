"""Resolve a named room palette cycle to the slot accepted by SCUMM v6."""

from dataclasses import dataclass

from .palette_animation import PaletteCycle


def native_cycle_ticks(speed: int) -> int:
    """Stock roomOps 187 uses an inverse rate; zero ticks disables cycling."""
    if type(speed) is not int or not 0 <= speed <= 32767:
        raise ValueError("Die native Zyklusgeschwindigkeit braucht eine ganze Zahl von 0 bis 32767.")
    return 0 if speed == 0 else 0x4000 // (speed * 0x4C)


@dataclass(frozen=True)
class RoomCycleSpeed:
    name: str
    speed: int

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("Bitte einen Farbzyklus wählen.")
        native_cycle_ticks(self.speed)


def cycle_speed_scummc(action: RoomCycleSpeed, cycles: tuple[PaletteCycle, ...]) -> str:
    for slot, cycle in enumerate(cycles, 1):
        if cycle.name == action.name:
            if slot > 16:
                raise ValueError("Stock SCUMM v6 bietet nur 16 Farbzyklus-Slots.")
            return f"setRoomCycleDelay({slot},{action.speed});"
    raise ValueError(f"Farbzyklus {action.name} existiert nicht im Raum.")
