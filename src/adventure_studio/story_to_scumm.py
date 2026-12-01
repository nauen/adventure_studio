"""A deliberately bounded, deterministic story-to-SCUMM adapter.

Linear puzzle routes support free passages and locks requiring up to three
inventory items from any authored room. Unsupported narrative mechanics
fail closed instead of silently disappearing from the exported adventure.
"""

from __future__ import annotations

import re
import unicodedata

from .image_pipeline import ImageProvider, ImageRequest, IndexedImage
from .story_fixture_image import DeterministicStoryImageProvider, _PALETTE
from .scumm_assets import CombineRule, RoomAsset, RoomHotspot, TalkChoice, TalkRule, TalkStage, UseRule
from .scumm_project import ActorAsset, GameDocument
from .scumm_costume import CostumeAsset, CostumeFrame, CostumeDirection, CostumeAnimation
from .story import Story, verify_story
from .studio_preview import preview_room_width
from .targets import RoomGeometry


_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_PICKUP_COLORS = (3, 7, 8)
_INVENTORY_COLORS = (*_PICKUP_COLORS, 9, 10, 11, 12, 13, 14)
FIXTURE_INVENTORY_LIMIT = len(_INVENTORY_COLORS)
_INVENTORY_EXTRA_PALETTE = ((245, 100, 60), (85, 95, 245),
                         (255, 155, 35), (175, 80, 240),
                         (100, 245, 190), (235, 110, 130))


def _text(value: str) -> str:
    # The current demo character set supports ASCII, not arbitrary Unicode.
    # Keep this deterministic and separate from authored story content.
    value = unicodedata.normalize("NFKD", value.replace("ß", "ss"))
    value = value.encode("ascii", "ignore").decode("ascii")
    value = " ".join(value.replace('"', "'").replace("\\", "-").split())
    if not value:
        raise ValueError("Story text cannot be represented in the demo font")
    if len(value) > 160:
        raise ValueError("Story text exceeds the SCUMM demo text limit")
    return value


def _sprite(index: int, interior: int) -> bytes:
    return bytes(index if x in (0, 15) or y in (0, 15) else interior
                 for y in range(16) for x in range(16))


def _item_xy(story: Story, item_id: str, default_x: int,
             default_y: int, room_width: int) -> tuple[int, int]:
    placement = next((p for p in story.placements if p.item_id == item_id), None)
    if placement is None:
        return default_x, default_y
    if placement.x + 16 > room_width or placement.y + 16 > 200:
        raise ValueError(f"Item placement exceeds room geometry: {item_id}")
    return placement.x, placement.y


def _room_image(provider: ImageProvider, scene_id: str, width: int, goal: bool) -> IndexedImage:
    request = ImageRequest(f"scene-{scene_id.lower()}-{'goal' if goal else 'main'}",
                           f"Story scene {scene_id}", width, 200)
    image = provider.generate(request)
    if (image.width, image.height) != (width, 200):
        raise ValueError(f"Wrong generated scene dimensions: {scene_id}")
    return image


def _character_dialogue_objects(story: Story, scene_id: str, room_width: int
                                ) -> tuple[tuple[RoomHotspot, ...], tuple[TalkRule, ...]]:
    """Compile reachable branching dialogue stages into native answer hotspots.

    The authored graph may loop through a choice point; each stage owns distinct
    clickable objects, and the room script changes their visibility natively.
    """
    result = []
    rules = []
    for index, actor in enumerate(c for c in story.characters if c.scene_id == scene_id):
        if not _ID.fullmatch(actor.id):
            raise ValueError("Character ID is not a valid SCUMM identifier")
        dialogues = [d for d in story.dialogues if d.scene_id == scene_id and
                     next(n for n in story.dialogue_nodes if n.id == d.entry_node_id).speaker_id == actor.id]
        if len(dialogues) > 1:
            raise ValueError(f"Only one dialogue per character is supported: {actor.id}")
        lines = []
        line_speakers = []
        linear_actor_ids: tuple[str, ...] = ()
        linear_directions: tuple[str | None, ...] = ()
        if dialogues:
            dialogue = dialogues[0]
            nodes = {n.id: n for n in story.dialogue_nodes if n.dialogue_id == dialogue.id}
            by_node = {node_id: [c for c in story.dialogue_choices if c.node_id == node_id]
                       for node_id in nodes}
            entry_choice_node = None

            multi = (len({n.speaker_id for n in nodes.values()}) > 1
                     or any(n.face_direction is not None for n in nodes.values()))
            actor_lines = []
            actor_directions = []
            base = f"room.{scene_id.lower()}.dialogue.{len(rules)}"

            def bind(key: str, speaker: str, direction: str | None) -> None:
                if multi:
                    actor_lines.append((key, f"Speaker{speaker}"))
                if direction is not None:
                    actor_directions.append((key, direction))

            def follow(start: str | None) -> tuple[tuple[str, ...], str | None, tuple[str, ...]]:
                collected = []
                speakers = []
                visited = set()
                current = start
                while current is not None:
                    if current in visited:
                        raise ValueError("Dialogue line cycle without choice point")
                    visited.add(current)
                    node = nodes[current]
                    if by_node[current]:
                        return tuple(collected), current, tuple(speakers)
                    collected.append(_text(node.text))
                    speakers.append((node.speaker_id, node.face_direction))
                    if len(collected) > 16:
                        raise ValueError("Dialogue text chain exceeds sixteen lines")
                    current = node.next_node_id
                return tuple(collected), None, tuple(speakers)

            current = dialogue.entry_node_id
            visited = set()
            while current is not None and not by_node[current]:
                if current in visited:
                    raise ValueError("Dialogue line cycle without choices")
                visited.add(current)
                node = nodes[current]
                lines.append(_text(node.text))
                line_speakers.append((node.speaker_id, node.face_direction))
                current = node.next_node_id
            if current is not None:
                entry_choice_node = current
                lines.append(_text(nodes[current].text))
                line_speakers.append((nodes[current].speaker_id, nodes[current].face_direction))
                for line_index, (speaker, direction) in enumerate(line_speakers):
                    bind(f"{base}.opening.{line_index}", speaker, direction)
                if len(lines) > 16:
                    raise ValueError("Dialogue opening exceeds sixteen lines")
                stages = []
                pending = [current]
                processed = set()
                stage_numbers = {node_id: number + 1 for number, node_id in enumerate(
                    sorted(node_id for node_id in nodes if by_node[node_id]))}
                while pending:
                    node_id = pending.pop(0)
                    if node_id in processed:
                        continue
                    processed.add(node_id)
                    source_choices = by_node[node_id]
                    if len(source_choices) > 3:
                        raise ValueError("SCUMM dialogue UI supports at most three answers per stage")
                    stage_choices = []
                    for choice_index, choice in enumerate(source_choices):
                        response, target, response_speakers = follow(choice.next_node_id)
                        requirements = tuple(item.id if item.scene_id == scene_id else
                                             f"{item.scene_id}::{item.id}"
                                             for item_id in choice.requires_inventory
                                             for item in story.items if item.id == item_id)
                        if target is not None:
                            pending.append(target)
                        answer_id = (f"Answer{actor.id}{choice_index + 1}" if node_id == entry_choice_node
                                     else f"Answer{actor.id}N{stage_numbers[node_id]}C{choice_index + 1}")
                        answer_x = 240 + choice_index * 24
                        # All answer objects must fit the 144px playable
                        # viewport, not merely the full 200px room image.
                        # y=130 with h=16 crashes stock ScummVM's renderer.
                        answer_y = 120 if node_id == entry_choice_node else 100
                        if answer_x + 16 > room_width or not _ID.fullmatch(answer_id):
                            raise ValueError("Dialogue answer hotspot exceeds room exporter limits")
                        result.append(RoomHotspot(answer_id, _text(choice.text), _text(choice.text),
                                                  answer_x, answer_y, 16, 16,
                                                  sprite_pixels=_sprite(7, 3)))
                        stage_choices.append(TalkChoice(answer_id, _text(choice.text), response,
                                                        "Entry" if target == entry_choice_node else
                                                        f"Stage{target}" if target is not None else None,
                                                        requirements))
                        prefix = (base if node_id == entry_choice_node else
                                  f"{base}.stage.{len(stages)}")
                        for line_index, (speaker, direction) in enumerate(response_speakers):
                            bind(f"{prefix}.choice.{choice_index}.reply.{line_index}", speaker, direction)
                    if node_id == entry_choice_node:
                        root_choices = tuple(stage_choices)
                    else:
                        stages.append(TalkStage(f"Stage{node_id}", (_text(nodes[node_id].text),),
                                                tuple(stage_choices)))
                        bind(f"{base}.stage.{len(stages) - 1}.opening.0",
                             nodes[node_id].speaker_id, nodes[node_id].face_direction)
                rules.append(TalkRule(actor.id, tuple(lines), root_choices, tuple(stages),
                                      tuple(actor_lines), tuple(actor_directions)))
            else:
                if len(lines) > 16:
                    raise ValueError("Dialogue opening exceeds sixteen lines")
                if multi:
                    linear_actor_ids = tuple(f"Speaker{speaker}" for speaker, _ in line_speakers)
                    linear_directions = (tuple(direction for _, direction in line_speakers)
                                         if any(direction is not None for _, direction in line_speakers)
                                         else ())
        x = 185 + index * 35
        if x + 16 > room_width:
            raise ValueError("Too many characters for automatic room layout")
        result.append(RoomHotspot(actor.id, _text(actor.name), _text(actor.description),
                                  x, 110, 16, 16, sprite_pixels=_sprite(6, 3),
                                  talk_lines=tuple(lines) if not rules or rules[-1].speaker_id != actor.id else (),
                                  talk_actor_lines=linear_actor_ids,
                                  talk_face_directions=linear_directions,
                                  talk_rewards=tuple(i.id for i in story.items if i.given_by == actor.id)))
    return tuple(result), tuple(rules)


def compile_story_to_scumm(story: Story, image_provider: ImageProvider | None = None) -> GameDocument:
    """Compile bounded linear item-and-door puzzles, never story-authored scripts."""
    verify_story(story)
    if story.assets:
        raise ValueError("SCUMM exporter does not yet support versioned asset references")
    provider = image_provider if image_provider is not None else DeterministicStoryImageProvider()
    route_puzzles = tuple(p for p in story.puzzles if p.opens_scene_id is not None)
    local_puzzles = tuple(p for p in story.puzzles if p.opens_scene_id is None)
    if (len(story.chapters) != 1 or not 1 <= len(route_puzzles) < 64
            or len(story.scenes) != len(route_puzzles) + 1):
        raise ValueError("Exporter supports one chapter and a linear route of two to 64 rooms")
    # Follow scene transitions, never incidental input ordering. Acyclic,
    # complete use of all puzzles and scenes is a strict export precondition.
    route = [story.starting_scene_id]
    ordered_puzzles = []
    remaining = {p.id: p for p in route_puzzles}
    while remaining:
        candidates = [p for p in remaining.values() if p.scene_id == route[-1]]
        if len(candidates) != 1:
            raise ValueError("Door puzzles must form one unbranched route")
        puzzle = candidates[0]
        if (puzzle.opens_scene_id is None or puzzle.opens_scene_id in route
                or len(puzzle.requires) > 3):
            raise ValueError("Each passage must unlock a new scene using zero to three items")
        ordered_puzzles.append(puzzle)
        route.append(puzzle.opens_scene_id)
        del remaining[puzzle.id]
    if len(set(route)) != len(story.scenes) or ordered_puzzles[-1].id != story.final_puzzle_id:
        raise ValueError("Final puzzle must unlock the last scene in the route")
    if any(not _ID.fullmatch(id_) for id_ in
           [*(c.id for c in story.chapters), *(s.id for s in story.scenes),
            *(i.id for i in story.items), *(p.id for p in story.puzzles),
            *(c.id for c in story.characters), *(r.id for r in story.recipes)]):
        raise ValueError("Story identifiers must be valid SCUMM identifiers")
    exit_ids = {"Door", "Door2", "Back2", "Back3"}
    exit_ids.update(f"Door{i}" for i in range(2, len(route)))
    exit_ids.update(f"Back{i}" for i in range(2, len(route) + 1))
    if (exit_ids & {i.id for i in story.items}
            or any(f"DoorLocal{p.id}" in {i.id for i in story.items}
                   for p in local_puzzles)):
        raise ValueError("Story item conflicts with generated exit identifier")
    pickups_by_puzzle = [tuple(next(i for i in story.items if i.id == required)
                               for required in puzzle.requires) for puzzle in ordered_puzzles]
    local_pickups = {
        p.id: tuple(next(i for i in story.items if i.id == required) for required in p.requires)
        for p in local_puzzles
    }
    if any(not 1 <= len(p.requires) <= 3 for p in local_puzzles):
        raise ValueError("Local puzzle requires one to three inventory items")
    referenced = {item for puzzle in story.puzzles for item in puzzle.requires}
    by_id = {i.id: i for i in story.items}

    def inventory_ref(item, scene_id):
        return item.id if item.scene_id == scene_id else f"{item.scene_id}::{item.id}"

    inputs = [i for recipe in story.recipes for i in recipe.ingredients]
    produced = {recipe.result_item_id for recipe in story.recipes}
    if len(inputs) != len(set(inputs)):
        raise ValueError("A recipe ingredient cannot be consumed by multiple recipes")
    if any(any(by_id[i].scene_id != by_id[recipe.result_item_id].scene_id
               for i in recipe.ingredients) for recipe in story.recipes):
        raise ValueError("Recipe ingredients and result must belong to one room")
    used_inventory = referenced | set(inputs) | produced | {
        item for choice in story.dialogue_choices for item in choice.requires_inventory}
    if any(i.role in ("pickup", "crafted") and i.id not in used_inventory
           and not i.keep_unreferenced for i in story.items):
        raise ValueError("Unreferenced pickup mechanics are not yet supported")
    for scene in story.scenes:
        if sum(i.role == "decoration" and i.scene_id == scene.id for i in story.items) > 4:
            raise ValueError("Too many decorations for the current automatic layout")

    # Side locks are native room objects, not scene transitions. Preserve
    # the linear exit route and author additional local UseRule targets in it.
    result = []
    pickup_number = 0
    colors = _INVENTORY_COLORS
    inventory_count = sum(i.role in ("pickup", "crafted") for i in story.items)
    if inventory_count > FIXTURE_INVENTORY_LIMIT:
        raise ValueError(f"Current visual fixture supports at most {FIXTURE_INVENTORY_LIMIT} inventory objects across the route")
    # Inventory verb images use indices of the active room palette, so
    # reserve the same extended colors even in rooms without pickups.
    extra_palette = _INVENTORY_EXTRA_PALETTE[:max(0, inventory_count - len(_PICKUP_COLORS))]
    for scene_index, scene_id in enumerate(route):
        goal = scene_index == len(ordered_puzzles)
        puzzle = ordered_puzzles[scene_index] if not goal else None
        pickups = pickups_by_puzzle[scene_index] if not goal else ()
        room_local_puzzles = tuple(p for p in local_puzzles if p.scene_id == scene_id)
        local_room_pickups = tuple(item for p in room_local_puzzles for item in local_pickups[p.id])
        width = preview_room_width(story, scene_id)
        decorations = [i for i in story.items if i.role == "decoration" and i.scene_id == scene_id]
        hotspots = [RoomHotspot(i.id, _text(i.name), _text(i.description),
                                *_item_xy(story, i.id, 160 + index * 40, 100, width), 16, 16,
                                sprite_pixels=_sprite(1, 4))
                    for index, i in enumerate(decorations)]
        actors, talk_rules = _character_dialogue_objects(story, scene_id, width)
        hotspots.extend(actors)
        if scene_index > 0 and (len(route) > 2 or not ordered_puzzles[scene_index - 1].requires):
            # Visible, unconditional passage back to the previous story scene.
            # Object ownership and door states belong to the SCUMM engine;
            # revisit tests must prove that they survive these transitions.
            hotspots.append(RoomHotspot(f"Back{scene_index + 1}", "back", "Back to previous room.",
                                        120, 100, 16, 16, False,
                                        _sprite(1, 4) if (not ordered_puzzles[scene_index - 1].requires
                                                          or not goal and width == 320) else _sprite(8, 1),
                                        exit_destination=route[scene_index - 1]))
        room_recipes = tuple(r for r in story.recipes if by_id[r.result_item_id].scene_id == scene_id)
        if room_recipes:
            # Preserve authored inventory order, including hidden recipe outputs.
            room_inventory = tuple(i for i in story.items if i.scene_id == scene_id
                                   and i.role in ("pickup", "crafted"))
        else:
            # Keep established local ordering without copying foreign pickups.
            ordered_items = (*pickups, *local_room_pickups, *story.items)
            room_inventory = tuple(dict.fromkeys(i for i in ordered_items
                                                 if i.scene_id == scene_id and i.role == "pickup"))
        for index, item in enumerate(room_inventory):
            hotspots.append(RoomHotspot(item.id, _text(item.name), _text(item.description),
                                        *_item_xy(story, item.id, (200 if width == 320 else 355) + index * 26,
                                                  100, width), 16, 16, True,
                                        _sprite(colors[pickup_number], 2)))
            pickup_number += 1
        if not goal:
            door_id = "Door" if scene_index == 0 else f"Door{scene_index + 1}"
            x = (280 if width == 320 else
                 500 if room_recipes and len(room_inventory) > 5 else 450)
            hotspots.append(RoomHotspot(door_id, "the exit" if pickups else _text(puzzle.title),
                                        _text(puzzle.title), x, 100, 16, 16, False,
                                        _sprite(4, 1) if pickups else _sprite(1, 4),
                                        open_sprite_pixels=_sprite(5, 2) if pickups else None,
                                        exit_destination=puzzle.opens_scene_id))
        if room_local_puzzles:
            for index, local in enumerate(room_local_puzzles):
                x = (24 if width == 320 else 500) + index * 24
                if x + 16 > width:
                    raise ValueError("Too many local doors for automatic room layout")
                hotspots.append(RoomHotspot(f"DoorLocal{local.id}", _text(local.title),
                                            _text(local.title), x, 100, 16, 16,
                                            False, _sprite(4, 1),
                                            open_sprite_pixels=_sprite(5, 2)))
        image = _room_image(provider, scene_id, width, goal)
        palette = image.palette
        if extra_palette:
            if len(palette) != len(_PALETTE):
                raise ValueError("Extended inventory rooms require the nine-color base palette")
            palette += extra_palette
        result.append(RoomAsset(
            scene_id, RoomGeometry(width, 200, 320, 200), image.pixels, palette,
            hotspots=tuple(hotspots), demo_walk_to_x=540 if width == 640 and not actors else None,
            use_rules=((UseRule(inventory_ref(pickups[0], scene_id), door_id, _text(puzzle.title), open_target=True,
                                requires_inventory=tuple(inventory_ref(item, scene_id) for item in pickups[1:])),)
                       if pickups else ()) + tuple(
                           UseRule(inventory_ref(local_pickups[p.id][0], scene_id), f"DoorLocal{p.id}",
                                   _text(p.title), open_target=True,
                                   requires_inventory=tuple(inventory_ref(item, scene_id) for item in local_pickups[p.id][1:]))
                           for p in room_local_puzzles),
            goal_text=_text(ordered_puzzles[-1].title) if goal else None,
            combine_rules=tuple(CombineRule(r.ingredients[0], r.ingredients[1], r.result_item_id,
                                            _text(r.title)) for r in room_recipes),
            talk_rules=talk_rules,
        ))
    active_speakers = {actor for room in result for dialogue in room.talk_rules
                       for _line, actor in dialogue.actor_lines}
    active_speakers.update(actor for room in result for hotspot in room.hotspots
                           for actor in hotspot.talk_actor_lines)
    if not active_speakers:
        return GameDocument(story.chapters[0].id + "Game", tuple(result))
    palette = [(0, 0, 0)] * 48
    # Keep costume ink distinct from the magenta answer-object probe color.
    palette[17] = (50, 220, 220)
    figure = CostumeAsset("DialogueFigure", tuple(palette),
                          (CostumeFrame("Pose", 8, 8, bytes([1] * 64), -4, -8),),
                          (CostumeAnimation("stand", tuple(
                              CostumeDirection(direction, ("Pose",))
                              for direction in ("N", "E", "S", "W"))),))
    speaker_actors = []
    for scene_id in route:
        characters = [char for char in story.characters if char.scene_id == scene_id]
        for index, character in enumerate(characters):
            actor_id = f"Speaker{character.id}"
            if actor_id in active_speakers:
                speaker_actors.append(ActorAsset(actor_id, figure.name, scene_id,
                                                 185 + index * 35, 70,
                                                 display_name=_text(character.name)))
    return GameDocument(story.chapters[0].id + "Game", tuple(result),
                        costumes=(figure,), actors=tuple(speaker_actors))
