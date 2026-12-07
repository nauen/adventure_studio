"""Typed SCUMM v6 proximity for an author's existing room conditions."""
from dataclasses import dataclass
import re


DISTANCE_KIND = "actor-distance"
DISTANCE_PREFIX = f"native:{DISTANCE_KIND}:"


_SYMBOL = re.compile(r"[A-Za-z][A-Za-z0-9_]*")


@dataclass(frozen=True)
class DistanceEndpoint:
    kind: str
    resource: str | None = None
    point: tuple[int, int] | None = None

    def __post_init__(self):
        if self.kind == "point":
            if (self.resource is not None or not isinstance(self.point, tuple)
                    or len(self.point) != 2 or any(type(v) is not int or not 0 <= v <= 32767 for v in self.point)):
                raise ValueError("Ein Raumpunkt benötigt zwei ganze gültige Weltkoordinaten.")
        elif (self.kind not in ("actor", "object") or self.point is not None
              or not isinstance(self.resource, str) or not _SYMBOL.fullmatch(self.resource)):
            raise ValueError("Bitte eine Figur oder ein Raumobjekt als Abstandsziel wählen.")


@dataclass(frozen=True)
class DistancePredicate:
    left: DistanceEndpoint
    right: DistanceEndpoint
    operator: str
    value: int

    kind = DISTANCE_KIND

    @property
    def subject(self):
        return self.left.resource

    def __post_init__(self):
        if self.operator not in ("==", "!=", "<", "<=", ">", ">="):
            raise ValueError("Ein Abstand benötigt einen Vergleich.")
        # One native signed ScummC immediate for the authored comparison.
        if type(self.value) is not int or not 0 <= self.value <= 32767:
            raise ValueError("Ein Abstand benötigt eine ganze Zahl zwischen 0 und 32767.")

def distance_subject_token(endpoint: DistanceEndpoint) -> str:
    if endpoint.kind == "object":
        return f"object@{endpoint.resource}"
    if endpoint.kind == "actor":
        return endpoint.resource
    raise ValueError("Bitte eine Figur oder ein Raumobjekt als Bezug wählen.")


def relative_distance_target(predicate):
    end = predicate.right
    suffix = f"{end.point[0]}:{end.point[1]}" if end.kind == "point" else end.resource
    return f"{DISTANCE_PREFIX}{distance_subject_token(predicate.left)}:{end.kind}:{suffix}"


def distance_source(predicate: DistancePredicate, *, actor_ids, object_ids, width, height):
    """Emit a typed comparison that does not evaluate unsafe or unavailable distances."""
    endpoints = (predicate.left, predicate.right)
    guards, actors = [], []
    for end in endpoints:
        if end.kind == "actor":
            if end.resource not in actor_ids:
                raise ValueError("Die Abstandsmessung benötigt eine vorhandene Figur.")
            guards.append(f"getActorRoom({end.resource}) == VAR_ROOM")
            actors.append(end.resource)
        elif end.kind == "object":
            if end.resource not in object_ids:
                raise ValueError("Die Abstandsmessung benötigt ein Objekt aus diesem Raum.")
            guards.append(f"getObjectOwner({end.resource}) == 15")
        elif not (end.point[0] < width and end.point[1] < height):
            raise ValueError("Der Abstandspunkt liegt außerhalb des Raums.")

    if len(actors) == 2:
        # Stock v6 divides by the integer average of the two X scales.
        guards.append(f"(getActorXScale({actors[0]}) + getActorXScale({actors[1]})) >= 2")
    left, right = sorted(endpoints, key=lambda end: end.kind == "point")
    if left.kind == "point":
        query = f"getDistPtPt({left.point[0]},{left.point[1]},{right.point[0]},{right.point[1]})"
    elif right.kind == "point":
        query = f"getDistObjPt({left.resource},{right.point[0]},{right.point[1]})"
    else:
        query = f"getDistObjObj({left.resource},{right.resource})"
    comparison = f"(({query} >= 0) && ({query} {predicate.operator} {predicate.value}))"
    # ScummC evaluates both sides of &&. A ternary really branches,
    # so the native opcode is never called for an unsafe denominator.
    return f"(({' && '.join(guards)}) ? {comparison} : 0)" if guards else comparison
