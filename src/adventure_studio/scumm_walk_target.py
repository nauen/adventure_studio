"""Named targets for classic v6 figure movement and facing."""

from dataclasses import dataclass
import re


_SYMBOL = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

WALK_TO_OBJECT_KIND = "Zu einem Raumobjekt laufen"
WALK_TO_ACTOR_KIND = "Zu einer Figur laufen"
WALK_TARGET_KINDS = (WALK_TO_OBJECT_KIND, WALK_TO_ACTOR_KIND)
FACE_OBJECT_KIND = "Zu einem Raumobjekt drehen"
FACE_ACTOR_KIND = "Zu einer Figur drehen"
FACE_TARGET_KINDS = (FACE_OBJECT_KIND, FACE_ACTOR_KIND)
PLACE_OBJECT_KIND = "An einem Raumobjekt platzieren"
NAMED_TARGET_KINDS = (*WALK_TARGET_KINDS, *FACE_TARGET_KINDS, PLACE_OBJECT_KIND)


@dataclass(frozen=True)
class WalkActorTargetStep:
    actor_id: str
    target_kind: str
    target_id: str
    # Zero chooses stock ScummVM's width-based default for an Actor.
    # An object has its own native walk-to point and ignores this argument.
    distance: int = 0


@dataclass(frozen=True)
class FaceActorTargetStep:
    actor_id: str
    target_kind: str
    target_id: str

@dataclass(frozen=True)
class PlaceActorAtObjectStep:
    actor_id: str
    target_id: str


def validate_actor_target(step: WalkActorTargetStep | FaceActorTargetStep, actors, objects) -> None:
    if (not isinstance(step.actor_id, str) or step.actor_id not in actors
            or not isinstance(step.target_id, str)):
        raise ValueError("Bitte eine Figur im aktuellen Raum und ein Ziel auswählen.")
    if step.target_kind == "object":
        if step.target_id not in objects or (isinstance(step, WalkActorTargetStep)
                and (type(step.distance) is not int or step.distance != 0)):
            raise ValueError("Bitte ein Objekt mit eigenem Anlaufpunkt im Raum wählen.")
    elif step.target_kind == "actor":
        if step.target_id == step.actor_id or step.target_id not in actors:
            raise ValueError("Bitte eine andere Figur im Raum als Ziel wählen.")
        # ScummC's signed immediate supports these values directly. A negative
        # offset moves past the target instead of stopping in front of it.
        if isinstance(step, WalkActorTargetStep) and (
                type(step.distance) is not int or not -32768 <= step.distance <= 32767):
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

def place_actor_at_object_source(step: PlaceActorAtObjectStep, room: str, indent: str, *, resource_room=False) -> str:
    if not all(_SYMBOL.fullmatch(symbol) for symbol in (step.actor_id, step.target_id, room)):
        raise ValueError("Invalid native placement symbols")
    # Classic v6's room owner is 0x0F. A carried or absent object must not
    # trigger the interpreter's default 160,120 placement.
    room_var = "VAR_ROOM_RESOURCE" if resource_room else "VAR_ROOM"
    return (f"{indent}if ({room_var} == {room} && getObjectOwner({step.target_id}) == 15) {{\n"
            f"{indent}    putActorAtObject({step.actor_id}, {step.target_id}, VAR_ROOM);\n"
            f"{indent}}}\n")


def face_actor_target_source(step: FaceActorTargetStep, indent: str) -> tuple[str, str]:
    if not _SYMBOL.fullmatch(step.actor_id) or not _SYMBOL.fullmatch(step.target_id):
        raise ValueError("Invalid native facing symbols")
    actor = f"getActorRoom({step.actor_id}) == VAR_ROOM"
    target = f" && getActorRoom({step.target_id}) == VAR_ROOM" if step.target_kind == "actor" else ""
    return (f"{indent}if ({actor}{target}) {{\n"
            f"{indent}    actorFace({step.actor_id}, {step.target_id});\n"
            f"{indent}}}\n",
            f"{indent}if ({actor}) {{\n"
            f"{indent}    waitForTurn({step.actor_id});\n"
            f"{indent}}}\n")
