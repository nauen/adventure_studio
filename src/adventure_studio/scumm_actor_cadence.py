"""Native timing operand for Classic SCUMM v6 costume animation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ActorAnimationCadenceStep:
    """Set one Actor's ticks per frame without changing its costume frames."""
    actor_id: str
    ticks: int

    def __post_init__(self):
        if not isinstance(self.actor_id, str) or not self.actor_id:
            raise ValueError("Bitte einen Actor auswählen.")
        if type(self.ticks) is not int or not 0 <= self.ticks <= 255:
            raise ValueError("Animationsrhythmus braucht 0 bis 255 native Ticks pro Frame.")

    def operation(self) -> str:
        # Native v6 uses a byte. Zero and one both advance each simulation tick;
        # zero does not pause, and there is no special restore operand.
        return f"setActorAnimSpeed({self.ticks});"
