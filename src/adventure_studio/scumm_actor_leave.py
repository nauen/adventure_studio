"""Remove an NPC from the stage without creating a dummy room."""

from dataclasses import dataclass
import re

ACTOR_LEAVE_KIND = "Figur aus der Szene nehmen"


@dataclass(frozen=True)
class ActorLeaveStep:
    actor_id: str

    def scummc(self, indent: str) -> str:
        if not isinstance(self.actor_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.actor_id):
            raise ValueError("Für den Szenenabgang eine vorhandene Figur wählen.")
        # Room zero removes a non-player actor from the stage, but must
        # never be written to the currently controlled actor.
        actor = self.actor_id
        return (f"{indent}if (VAR_EGO != {actor} && getActorRoom({actor}) == VAR_ROOM) {{\n"
                f"{indent}    putActorAt({actor}, 0, 0, 0);\n"
                f"{indent}}}\n")
