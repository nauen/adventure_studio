"""Named targets for the classic v6 authored walk action."""

from dataclasses import dataclass
import re


_SYMBOL = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

WALK_TO_OBJECT_KIND = "Zu einem Raumobjekt laufen"
WALK_TO_ACTOR_KIND = "Zu einer Figur laufen"
WALK_TARGET_KINDS = (WALK_TO_OBJECT_KIND, WALK_TO_ACTOR_KIND)


@dataclass(frozen=True)
class WalkActorTargetStep:
    actor_id: str
    target_kind: str
    target_id: str
    # Zero chooses stock ScummVM's width-based default for an Actor.
    # An object has its own native walk-to point and ignores this argument.
    distance: int = 0


def validate_walk_actor_target(step: WalkActorTargetStep, actors, objects) -> None:
    if (not isinstance(step.actor_id, str) or step.actor_id not in actors
            or not isinstance(step.target_id, str)):
        raise ValueError("Bitte eine Figur im aktuellen Raum und ein Ziel auswählen.")
    if step.target_kind == "object":
        if step.target_id not in objects or type(step.distance) is not int or step.distance != 0:
            raise ValueError("Bitte ein Objekt mit eigenem Anlaufpunkt im Raum wählen.")
    elif step.target_kind == "actor":
        if step.target_id == step.actor_id or step.target_id not in actors:
            raise ValueError("Bitte eine andere Figur im Raum als Laufziel wählen.")
        # ScummC's signed immediate supports these values directly. A negative
        # offset moves past the target instead of stopping in front of it.
        if type(step.distance) is not int or not -32768 <= step.distance <= 32767:
            raise ValueError("Der Versatz für das Figurenziel benötigt eine ganze Zahl zwischen −32768 und 32767.")
    else:
        raise ValueError("Bitte ein Objekt oder eine Figur als Laufziel auswählen.")


def walk_actor_target_source(step: WalkActorTargetStep, indent: str = "") -> str:
    """Emit the v6 opcode via ScummC, keeping target position runtime-bound."""
    if (not _SYMBOL.fullmatch(step.actor_id) or not _SYMBOL.fullmatch(step.target_id)
            or type(step.distance) is not int):
        raise ValueError("Invalid native walking symbols or offset")
    return (f"{indent}if (getActorRoom({step.actor_id}) == VAR_ROOM) {{\n"
            f"{indent}    walkActorToObj({step.actor_id}, {step.target_id}, {step.distance});\n"
            f"{indent}}}\n")
