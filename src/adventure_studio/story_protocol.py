"""Strict JSON boundary for model-proposed story operations (no code execution)."""

from __future__ import annotations

import json
from dataclasses import MISSING, fields

from .story import (AssetRef, Chapter, Character, Dialogue, DialogueChoice,
                    DialogueNode, Item, Placement, Puzzle, Recipe, Scene)
from .story_changes import DeleteEntity, PutEntity, SetStoryEndpoint

_TYPES = {"chapter": Chapter, "scene": Scene, "character": Character,
          "item": Item, "puzzle": Puzzle, "recipe": Recipe, "placement": Placement,
          "dialogue": Dialogue, "dialogue_node": DialogueNode,
          "dialogue_choice": DialogueChoice, "asset": AssetRef}


def _string(value: object) -> bool:
    return isinstance(value, str) and 0 < len(value) <= 4096


def parse_operations(raw: str) -> tuple[PutEntity | DeleteEntity | SetStoryEndpoint, ...]:
    """Decode a bounded, allowlisted mutation request from an untrusted model."""
    if len(raw) > 200_000:
        raise ValueError("Proposal too large")
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {"operations"}:
        raise ValueError("Expected operations envelope")
    entries = data["operations"]
    if not isinstance(entries, list) or len(entries) > 100:
        raise ValueError("Too many operations")
    parsed = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid entity kind")
        if entry.get("op") == "set" and entry.get("kind") == "story":
            if (set(entry) != {"op", "kind", "field", "value"}
                    or entry.get("field") not in ("starting_scene_id", "final_puzzle_id")
                    or not _string(entry.get("value")) or not entry["value"].strip()):
                raise ValueError("Invalid Story endpoint operation")
            parsed.append(SetStoryEndpoint(entry["field"], entry["value"]))
            continue
        if entry.get("kind") not in _TYPES:
            raise ValueError("Invalid entity kind")
        kind = entry["kind"]
        if entry.get("op") == "delete" and set(entry) == {"op", "kind", "id"}:
            if not _string(entry["id"]):
                raise ValueError("Invalid ID")
            parsed.append(DeleteEntity(kind, entry["id"]))
        elif entry.get("op") == "put" and set(entry) == {"op", "kind", "entity"}:
            cls = _TYPES[kind]
            values = entry["entity"]
            if not isinstance(values, dict):
                raise ValueError("Invalid entity")
            expected = {f.name for f in fields(cls)}
            required = {f.name for f in fields(cls) if f.default is MISSING and f.default_factory is MISSING}
            if not required <= values.keys() or not values.keys() <= expected:
                raise ValueError("Unexpected or missing entity field")
            for name, value in values.items():
                if (cls is Puzzle and name == "requires"
                        or cls is Recipe and name == "ingredients"
                        or cls in (Dialogue, DialogueChoice) and name == "requires_inventory"):
                    if not isinstance(value, list) or len(value) > 50 or not all(_string(x) for x in value):
                        raise ValueError("Invalid requirements")
                elif ((cls is Puzzle and name in ("opens_scene_id","legacy_route_index","target_label","target_description"))
                      or (cls in (DialogueNode, DialogueChoice) and name == "next_node_id")
                      or (cls is Dialogue and name == "topic_title")
                      or (cls is Item and name in ("given_by", "given_on_choice", "given_by_puzzle"))) and value is None:
                    continue
                elif ((cls is Item and name == "keep_unreferenced")
                      or (cls is Dialogue and name == "answer_list")):
                    if type(value) is not bool:
                        raise ValueError("Invalid optional pickup flag" if cls is Item else "Invalid optional dialogue flag")
                elif cls is Puzzle and name == "legacy_route_index":
                    if type(value) is not int or value < 1:
                        raise ValueError("Invalid stable native route index")
                elif cls is Placement and name in ("x", "y"):
                    if type(value) is not int:
                        raise ValueError("Invalid placement coordinate")
                elif not _string(value):
                    raise ValueError(f"Invalid text field: {name}")
            if cls is Puzzle:
                values = {**values, "requires": tuple(values["requires"])}
            if cls is Recipe:
                values = {**values, "ingredients": tuple(values["ingredients"])}
            if cls in (Dialogue, DialogueChoice) and "requires_inventory" in values:
                values = {**values, "requires_inventory": tuple(values["requires_inventory"])}
            parsed.append(PutEntity(kind, cls(**values)))
        else:
            raise ValueError("Unknown operation shape")
    return tuple(parsed)
