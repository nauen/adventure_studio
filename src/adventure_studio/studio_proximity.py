"""Named authoring choices for room-relative proximity conditions."""
from collections import Counter
from .scumm_proximity import (DISTANCE_PREFIX, DistanceEndpoint, DistancePredicate,
                               distance_subject_token, relative_distance_target)


DISTANCE_POINT = "point"


def distance_point_token(x, y, *, width, height):
    if any(type(value) not in (int, float) or not 0 <= value < limit or value != int(value)
           for value, limit in ((x, width), (y, height))):
        raise ValueError(f"Bitte einen Raumpunkt innerhalb von X 0–{width - 1} und Y 0–{height - 1} eingeben.")
    entry = DistanceEndpoint("point", point=(int(x), int(y)))
    return f"{DISTANCE_POINT}:{entry.point[0]}:{entry.point[1]}"


def distance_point_fields(token):
    if isinstance(token, str) and token.startswith(f"{DISTANCE_POINT}:"):
        _, x, y = token.split(":")
        return DISTANCE_POINT, int(x), int(y)
    return token, None, None


def relative_distance_selection(resource, kind="actor"):
    return DISTANCE_PREFIX + distance_subject_token(DistanceEndpoint(kind, resource))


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
    token = tokens[0]
    left = (DistanceEndpoint("object", token.removeprefix("object@")) if token.startswith("object@")
            else DistanceEndpoint("actor", token))
    return DistancePredicate(left, right, operator, value)


def relative_distance_choices(room_objects, actors):
    entries = [("Raumobjekt", item.label or item.id, "object", item.id) for item in room_objects]
    entries += [("Figur", actor.display_name or actor.id, "actor", actor.id) for actor in actors]
    counts = Counter((label, name) for label, name, _, _ in entries)
    return [(f"{label}: {name}" if counts[label, name] == 1
             else f"{label}: {name} ({resource})", f"{kind}:{resource}")
            for label, name, kind, resource in entries] + [("Raumpunkt", DISTANCE_POINT)]
