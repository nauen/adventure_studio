"""Named inventory-recipe measurements for the separate Studio test game."""
from dataclasses import replace

from .scumm_assets import _inventory_origin, room_combination_bindings

PREFIX = "recipe|"


def _recipes(document):
    rooms = {room.name: room for room in document.rooms}
    for owner in document.rooms:
        for index, recipe in enumerate(owner.combine_rules):
            items = (*(_inventory_origin(owner.name, item) for item in (recipe.first_id, recipe.second_id)),
                     (owner.name, recipe.result_id))
            subjects = tuple(f"{room}::{item}" for room, item in items)
            names = tuple(next(h.label or h.id for h in rooms[room].hotspots if h.id == item)
                          for room, item in items)
            identity = PREFIX + "|".join(subjects)
            yield identity, owner.name, index, subjects, names


def recipe_choices(document):
    return [(f"{names[0]} + {names[1]} → {names[2]} ({owner})", identity)
            for identity, owner, _, _, names in _recipes(document)]


def _recipe(document, identity):
    matches = [row for row in _recipes(document) if row[0] == identity]
    if len(matches) != 1:
        raise ValueError("Für den Test eine vorhandene Inventarkombination wählen.")
    return matches[0]


def recipe_watches(document, identity, nonce, *, pause):
    from .scumm_inspection_watches import NativeInspectionWatches

    _, _, _, subjects, names = _recipe(document, identity)
    values = tuple("recipe-owner:" + subject for subject in subjects)
    return NativeInspectionWatches.from_selection(identity, values, nonce, dict(zip(values, names)), pause=pause)


def recipe_instrumentation(document, watches):
    from .scumm_inspection_watches import NativeInspectionWatches

    if not isinstance(watches, NativeInspectionWatches):
        raise ValueError("Für die Inventarkombination Zutaten und Ergebnis gemeinsam messen.")
    _, owner, ordinal, subjects, _ = _recipe(document, watches.interaction)
    if tuple(watch.variable for watch in watches.points) != tuple("recipe-owner:" + s for s in subjects):
        raise ValueError("Die Messwerte passen nicht zur gewählten Inventarkombination.")
    label = "Testpunkt: Inventarkombination"
    mapped = {}
    for room in document.rooms:
        for index, (canonical_room, canonical_index, rule) in enumerate(
                room_combination_bindings(room.name, document.rooms)):
            if (canonical_room, canonical_index) != (owner, ordinal):
                continue
            local_subjects = (rule.first_id, rule.second_id, rule.result_id)
            local_watches = replace(watches, points=tuple(
                replace(watch, variable="recipe-owner:" + subject)
                for watch, subject in zip(watches.points, local_subjects, strict=True)))
            mapped[room.name] = (index, local_watches, label)
    return mapped
