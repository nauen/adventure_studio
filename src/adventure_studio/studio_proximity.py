"""Named authoring choices for one figure-relative proximity condition."""
from collections import Counter
from .scumm_proximity import DistanceEndpoint, DistancePredicate

DISTANCE_KIND = "actor-distance"
DISTANCE_PREFIX = f"native:{DISTANCE_KIND}:"


def relative_distance_selection(actor_id):
    return DISTANCE_PREFIX + DistanceEndpoint("actor", actor_id).resource


def relative_distance_target(predicate):
    base = relative_distance_selection(predicate.left.resource)
    end = predicate.right
    suffix = f"{end.point[0]}:{end.point[1]}" if end.kind == "point" else end.resource
    return f"{base}:{end.kind}:{suffix}"


def parse_relative_distance(target, operator, value):
    if not isinstance(target, str) or not target.startswith(DISTANCE_PREFIX):
        raise ValueError("Bitte einen Abstand zwischen zwei gültigen Bezugspunkten wählen.")
    tokens = target.removeprefix(DISTANCE_PREFIX).split(":")
    if len(tokens) == 3 and tokens[1] in ("actor", "object"):
        right = DistanceEndpoint(tokens[1], tokens[2])
    elif len(tokens) == 4 and tokens[1] == "point" and all(
            field.isascii() and field.isdecimal() for field in tokens[2:]):
        right = DistanceEndpoint("point", point=(int(tokens[2]), int(tokens[3])))
    else:
        raise ValueError("Bitte eine Figur, ein Objekt oder einen Raumpunkt als Abstandsziel wählen.")
    return DistancePredicate(DistanceEndpoint("actor", tokens[0]), right, operator, value)


def relative_distance_choices(room_objects, actors):
    entries = [("Raumobjekt", item.label or item.id, "object", item.id) for item in room_objects]
    entries += [("Figur", actor.display_name or actor.id, "actor", actor.id) for actor in actors]
    counts = Counter((label, name) for label, name, _, _ in entries)
    return [(f"{label}: {name}" if counts[label, name] == 1
             else f"{label}: {name} ({resource})", f"{kind}:{resource}")
            for label, name, kind, resource in entries]
