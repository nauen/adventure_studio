"""Native Classic SCUMM v6 scale operands for authored Actor proportions."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ActorScaleStep:
    actor_id: str
    scale: int | None

    def __post_init__(self):
        if not isinstance(self.actor_id, str) or not self.actor_id:
            raise ValueError("Bitte einen Actor auswählen.")
        # Classic v6's _scalex and _scaley are bytes, not percentages.
        if self.scale is not None and (type(self.scale) is not int or not 0 <= self.scale <= 255):
            raise ValueError("Eine native Größe von 0 bis 255 oder die Walkbox-Perspektive wählen.")


def actor_scale_operations(step: ActorScaleStep) -> tuple[str, ...]:
    """Emit the authored mode. Both native box-mode commands clear force-clip."""
    if step.scale is None:
        return ("setActorFollowBoxes();",)
    return ("setActorIgnoreBoxes();", f"setActorScale({step.scale});")
