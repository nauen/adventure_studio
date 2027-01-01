"""Validated, all-or-nothing edits to the author's story model."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

from .story import (AssetRef, Chapter, Character, Dialogue, DialogueChoice,
                    DialogueNode, Item, Placement, Puzzle, Recipe, Scene,
                    Story, consolidate_story, validate_story, verify_story)


StoryEntity = Chapter | Scene | Character | Item | Puzzle | Recipe | Placement | Dialogue | DialogueNode | DialogueChoice | AssetRef
EntityKind = Literal["chapter", "scene", "character", "item", "puzzle", "recipe", "placement", "dialogue", "dialogue_node", "dialogue_choice", "asset"]

_COLLECTIONS: dict[str, tuple[str, type]] = {
    "chapter": ("chapters", Chapter),
    "scene": ("scenes", Scene),
    "character": ("characters", Character),
    "item": ("items", Item),
    "puzzle": ("puzzles", Puzzle),
    "recipe": ("recipes", Recipe),
    "placement": ("placements", Placement),
    "dialogue": ("dialogues", Dialogue),
    "dialogue_node": ("dialogue_nodes", DialogueNode),
    "dialogue_choice": ("dialogue_choices", DialogueChoice),
    "asset": ("assets", AssetRef),
}


@dataclass(frozen=True)
class PutEntity:
    kind: EntityKind
    entity: StoryEntity


@dataclass(frozen=True)
class DeleteEntity:
    kind: EntityKind
    id: str


@dataclass(frozen=True)
class SetStoryEndpoint:
    """A reviewed authoring operation on one of the two Story entry points."""
    field: Literal["starting_scene_id", "final_puzzle_id"]
    value: str


@dataclass(frozen=True)
class StoryDiff:
    kind: EntityKind
    id: str
    before: StoryEntity | None
    after: StoryEntity | None


@dataclass(frozen=True)
class StoryChangeReport:
    changes: tuple[StoryDiff, ...]
    playable_path: tuple[str, ...]
    consolidated: tuple[str, ...] = ()
    export_warning: str = ""
    final_goal_change: tuple[str, str] | None = None
    starting_scene_change: tuple[str, str] | None = None


def edit_story(story: Story, operations: tuple[PutEntity | DeleteEntity | SetStoryEndpoint, ...], *,
               final_puzzle_id: str | None = None) -> tuple[Story, StoryChangeReport]:
    """Apply a proposal to memory, then validate and solve before returning it.

    Deleting a referenced item/scene fails: the author/AI must explicitly repair
    affected narrative dependencies within the *same* proposal. This prevents
    surprising automatic story rewrites while preserving atomicity.
    """
    validate_story(story)
    return _apply_story_operations(story,operations,final_puzzle_id=final_puzzle_id)


def create_story(operations: tuple[PutEntity | DeleteEntity | SetStoryEndpoint, ...]) -> tuple[Story, StoryChangeReport]:
    """Build a fresh story in memory; no invalid seed can be persisted."""
    if any(isinstance(op, DeleteEntity) for op in operations):
        raise ValueError("Ein neues Projekt kann keine vorhandenen Einträge löschen.")
    return _apply_story_operations(Story((),(),(),(),(),"",""),operations)


def _apply_story_operations(story,operations,*,final_puzzle_id=None):
    collections = {kind: {entity.id: entity for entity in getattr(story, attr)}
                   for kind, (attr, _) in _COLLECTIONS.items()}
    touched = set()
    endpoints = {"starting_scene_id": story.starting_scene_id,
                 "final_puzzle_id": story.final_puzzle_id if final_puzzle_id is None else final_puzzle_id}
    for op in operations:
        if isinstance(op, SetStoryEndpoint):
            if (op.field not in endpoints or not isinstance(op.value, str) or not op.value.strip()
                    or ("story", op.field) in touched
                    or op.field == "final_puzzle_id" and final_puzzle_id is not None):
                raise ValueError("Invalid or repeated Story endpoint")
            touched.add(("story", op.field))
            endpoints[op.field] = op.value
            continue
        if op.kind not in _COLLECTIONS:
            raise ValueError(f"Unsupported kind: {op.kind}")
        _, cls = _COLLECTIONS[op.kind]
        id_ = op.entity.id if isinstance(op, PutEntity) else op.id
        key = (op.kind, id_)
        if not id_ or key in touched:
            raise ValueError(f"Empty ID or repeated operation: {key}")
        touched.add(key)
        if isinstance(op, PutEntity):
            if type(op.entity) is not cls:
                raise ValueError(f"Wrong entity type for {op.kind}")
            entity = op.entity
            old = collections[op.kind].get(id_)
            if isinstance(old,Puzzle) and old.legacy_route_index is not None:
                # A narrative edit may not silently rename an established
                # native passage and lose its painted state or authored cues.
                if entity.legacy_route_index not in (None,old.legacy_route_index):
                    raise ValueError(f"Native route identity cannot be renamed: {id_}")
                entity = replace(entity,legacy_route_index=old.legacy_route_index)
            collections[op.kind][id_] = entity
        elif isinstance(op, DeleteEntity):
            if id_ not in collections[op.kind]:
                raise ValueError(f"Unknown {op.kind}: {id_}")
            del collections[op.kind][id_]
        else:
            raise TypeError(f"Unsupported story operation: {type(op).__name__}")
    candidate = replace(story, **endpoints,
                        **{attr: tuple(collections[kind].values())
                                  for kind, (attr, _) in _COLLECTIONS.items()})
    candidate, removed = consolidate_story(candidate)
    for kind, (attr, _) in _COLLECTIONS.items():
        collections[kind] = {entity.id: entity for entity in getattr(candidate, attr)}
    playable_path = verify_story(candidate)
    diffs = []
    for kind, (attr, _) in _COLLECTIONS.items():
        before = {entity.id: entity for entity in getattr(story, attr)}
        after = collections[kind]
        for id_ in sorted(before.keys() | after.keys()):
            if before.get(id_) != after.get(id_):
                diffs.append(StoryDiff(kind, id_, before.get(id_), after.get(id_)))
    final_change=(story.final_puzzle_id,candidate.final_puzzle_id) if story.final_puzzle_id!=candidate.final_puzzle_id else None
    start_change=(story.starting_scene_id,candidate.starting_scene_id) if story.starting_scene_id!=candidate.starting_scene_id else None
    return candidate, StoryChangeReport(tuple(diffs), playable_path, removed, final_goal_change=final_change, starting_scene_change=start_change)
