"""A named figure match using the classic room's native hit test."""
from dataclasses import dataclass
import re

ACTOR_AT_POINT_KIND = "Figur an Raumpunkt prüfen"
ANY_ACTOR = "any-actor"


@dataclass(frozen=True)
class SampleActorAtPoint:
    name: str
    x: int
    y: int
    actor: str = ANY_ACTOR

    def scummc(self, width, height):
        if (type(self.x) is not int or type(self.y) is not int
                or not 0 <= self.x < width or not 0 <= self.y < height):
            raise ValueError("Der Prüfpunkt muss innerhalb des Raums liegen.")
        query = f"getActorAt({self.x},{self.y})"
        if self.actor == ANY_ACTOR:
            return f"({query} != 0)"
        if not isinstance(self.actor, str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.actor) is None:
            raise ValueError("Bitte eine gültige Figur als Vergleich wählen.")
        return f"({query} == {self.actor})"
