"""Named costume tracks selected for future native walks and stops."""

from dataclasses import dataclass


MOVEMENT_ANIMATION_KINDS = {
    "Laufanimation der Figur setzen": "walk",
    "Ruheanimation der Figur setzen": "stand",
}
_FRAME_OPERATIONS = {"walk": "setActorWalkFrame", "stand": "setActorStandFrame"}


@dataclass(frozen=True)
class ActorMovementAnimationStep:
    actor_id: str
    animation: str
    role: str

    def __post_init__(self):
        if not isinstance(self.actor_id, str) or not self.actor_id:
            raise ValueError("Bitte eine Figur wählen.")
        if not isinstance(self.animation, str) or not self.animation:
            raise ValueError("Bitte eine Kostümanimation wählen.")
        if not isinstance(self.role, str) or self.role not in _FRAME_OPERATIONS:
            raise ValueError("Unbekannte Bewegungsanimation.")


def movement_animation_choices(costume):
    # Classic ScummVM Actor::startAnimActor treats 0x38–0x3c as role
    # selectors, not physical COST slots. They cannot bind a raw track here.
    return tuple(anim for anim in costume.animations
                 if anim.index is not None and not 0x38 <= anim.index <= 0x3c)


def movement_animation_index(step, costume):
    for anim in movement_animation_choices(costume):
        if anim.name == step.animation:
            return anim.index
    raise ValueError("Die Animation ist kein direkt nutzbarer Kostümablauf dieser Figur.")


def movement_animation_command(step, costume):
    return f"{_FRAME_OPERATIONS[step.role]}({movement_animation_index(step, costume)});"
