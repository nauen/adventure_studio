"""A deliberately bounded, deterministic story-to-SCUMM adapter.

Room graphs support free passages and locks requiring inventory
items from any authored room. Unsupported narrative mechanics
fail closed instead of silently disappearing from the exported adventure.
"""

from __future__ import annotations

import re
from dataclasses import replace
import unicodedata

from .image_pipeline import ImageProvider, ImageRequest, IndexedImage
from .story_fixture_image import DeterministicStoryImageProvider, _PALETTE
from .scumm_assets import (CombineRule, RoomAsset, RoomHotspot, TalkChoice, TalkRule, TalkStage, UseRule,
                           talk_opening_line_id)
from .scumm_project import (ActorAsset, EndGameStep, GameDocument, InteractionSequence,
                            VoiceLineStep)
from .scumm_costume import CostumeAsset, CostumeFrame, CostumeDirection, CostumeAnimation
from .story import DialogueChoice, Story, verify_story
from .studio_preview import (automatic_position, dialogue_answer_position, preview_room_width,
                             ordered_room_inventory, primary_route, room_exit_layout,
                             room_return_layout, rooted_room_tree, legacy_goal_room_id)
from .studio_dialogue_list import (ANSWER_WIDTH, ANSWER_VIEWPORT_HEIGHT, answer_height,
                                   direct_answer_ids, render_room_answer)
from .targets import RoomGeometry, validate_project_room_count


_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_PICKUP_COLORS = (3, 7, 8)
_INVENTORY_COLORS = (*_PICKUP_COLORS, 9, 10, 11, 12, 13, 14)
FIXTURE_DISTINCT_INVENTORY_COLORS = len(_INVENTORY_COLORS)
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


def _item_xy(story: Story, item_id: str, index: int, start_x: int,
             spacing: int, room_width: int) -> tuple[int, int]:
    placement = next((p for p in story.placements if p.item_id == item_id), None)
    if placement is None:
        return automatic_position(index, start_x, spacing, room_width)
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
    characters = [actor for actor in story.characters if actor.scene_id == scene_id]
    nodes_by_id = {node.id: node for node in story.dialogue_nodes}
    choices_by_dialogue = {nodes_by_id[choice.node_id].dialogue_id for choice in story.dialogue_choices}
    actor_dialogues = {actor.id: [] for actor in characters}
    for dialogue in story.dialogues:
        if dialogue.scene_id == scene_id:
            actor_dialogues[nodes_by_id[dialogue.entry_node_id].speaker_id].append(dialogue)
    for dialogues in actor_dialogues.values():
        dialogues.sort(key=lambda dialogue: dialogue.topic_title is not None)
    converted = {actor: len(dialogues) > 1 and dialogues[0].id not in choices_by_dialogue
                 for actor, dialogues in actor_dialogues.items()}
    objects = [[] for _ in characters]
    rules = []
    # Append newly branched legacy conversations after prior rules, without
    # moving their actors or renumbering another speaker's opening/answer keys.
    for index, actor in sorted(enumerate(characters), key=lambda pair: converted[pair[1].id]):
        result = objects[index]
        if not _ID.fullmatch(actor.id):
            raise ValueError("Character ID is not a valid SCUMM identifier")
        dialogues = actor_dialogues[actor.id]
        legacy_opening = converted[actor.id]
        lines = []
        line_speakers = []
        linear_actor_ids: tuple[str, ...] = ()
        linear_directions: tuple[str | None, ...] = ()
        if dialogues:
            dialogue = dialogues[0]
            dialogue_ids = {d.id for d in dialogues}
            nodes = {n.id: n for n in story.dialogue_nodes if n.dialogue_id in dialogue_ids}
            by_node = {node_id: [c for c in story.dialogue_choices if c.node_id == node_id]
                       for node_id in nodes}
            if len(dialogues) > 1:
                # Keep the original questions in order; added topics reuse the
                # normal answer/stage lifecycle instead of a second speaker.
                menu = dialogue.entry_node_id
                while not by_node[menu] and nodes[menu].next_node_id is not None:
                    menu = nodes[menu].next_node_id
                by_node[menu].extend(DialogueChoice(
                    d.id, menu, d.topic_title or nodes[d.entry_node_id].text,
                    d.entry_node_id, d.requires_inventory)
                    for d in dialogues[1:])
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
                    bind(talk_opening_line_id(scene_id, actor.id, base, line_index, legacy_opening),
                         speaker, direction)
                stages = []
                pending = [current]
                processed = set()
                stage_numbers = {node_id: number + 1 for number, node_id in enumerate(
                    node_id for conversation in dialogues
                    for node_id in sorted(n.id for n in nodes.values()
                                          if n.dialogue_id == conversation.id and by_node[n.id]))}
                while pending:
                    node_id = pending.pop(0)
                    if node_id in processed:
                        continue
                    processed.add(node_id)
                    source_choices = by_node[node_id]
                    stage_choices = []
                    answer_top = 0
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
                        # Answer buttons must fit the actual 320x144 viewport.
                        # Keep the first three historical positions; additional
                        # choices use the available rows rather than a demo cap.
                        answer_x, answer_y = dialogue_answer_position(
                            choice_index, 120 if node_id == entry_choice_node else 100)
                        width, height = 16, 16
                        if dialogue.answer_list:
                            height = answer_height(_text(choice.text))
                            if answer_top + height > ANSWER_VIEWPORT_HEIGHT:
                                raise ValueError("Antworten passen nicht gleichzeitig ins Spielfeld. Gespräch in Antwortstufen aufteilen.")
                            answer_x, answer_y, width = 8, answer_top, ANSWER_WIDTH
                            answer_top += height
                        if not _ID.fullmatch(answer_id):
                            raise ValueError("Dialogue answer hotspot exceeds room exporter limits")
                        label = f"Antwort {choice_index + 1}" if dialogue.answer_list else _text(choice.text)
                        result.append(RoomHotspot(answer_id, label, _text(choice.text),
                                                  answer_x, answer_y, width, height,
                                                  sprite_pixels=_sprite(7, 3) if width == 16 else bytes([7])*width*height,
                                                  talk_rewards=tuple(item.id for item in story.items
                                                                     if item.given_by == actor.id
                                                                     and item.given_on_choice == choice.id)))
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
                                      tuple(actor_lines), tuple(actor_directions), legacy_opening, dialogue.answer_list))
            else:
                if multi:
                    linear_actor_ids = tuple(f"Speaker{speaker}" for speaker, _ in line_speakers)
                    linear_directions = (tuple(direction for _, direction in line_speakers)
                                         if any(direction is not None for _, direction in line_speakers)
                                         else ())
        x, y = automatic_position(index, 185, 35, room_width, 110)
        result.append(RoomHotspot(actor.id, _text(actor.name), _text(actor.description),
                                  x, y, 16, 16, sprite_pixels=_sprite(6, 3),
                                  talk_lines=tuple(lines) if not rules or rules[-1].speaker_id != actor.id else (),
                                  talk_actor_lines=linear_actor_ids,
                                  talk_face_directions=linear_directions,
                                  talk_rewards=tuple(i.id for i in story.items if i.given_by == actor.id
                                                     and i.given_on_choice is None)))
    return tuple(hotspot for group in objects for hotspot in group), tuple(rules)


def compile_story_to_scumm(story: Story, image_provider: ImageProvider | None = None, *,
                           room_widths=None, classic_presentation=None) -> GameDocument:
    """Compile item-and-door room graphs, never story-authored scripts."""
    verify_story(story)
    if story.assets:
        raise ValueError("SCUMM exporter does not yet support versioned asset references")
    provider = image_provider if image_provider is not None else DeterministicStoryImageProvider()
    route_puzzles = tuple(p for p in story.puzzles if p.opens_scene_id is not None)
    local_puzzles = tuple(p for p in story.puzzles if p.opens_scene_id is None)
    validate_project_room_count(len(story.scenes))
    if any(p.scene_id == p.opens_scene_id for p in route_puzzles):
        raise ValueError("A passage must connect distinct rooms")
    final = next(p for p in story.puzzles if p.id == story.final_puzzle_id)
    local_ending = final.opens_scene_id is None
    # Preserve the legacy unique-destination convention, but a shared
    # destination or return to the start needs an explicit passage ending.
    goal_room = legacy_goal_room_id(story)
    passage_ending = not local_ending and goal_room is None
    primary = primary_route(story)
    if not primary and not local_ending:
        raise ValueError("Final puzzle must unlock a room on a route from the start")
    tree = rooted_room_tree(story)
    # Keep legacy main-route room order and identifiers; append side
    # branches deterministically, independently of authoring list order.
    route = list(dict.fromkeys((story.starting_scene_id, *(p.opens_scene_id for p in primary))))
    for scene_id in route:
        for p in sorted(route_puzzles, key=lambda p: p.id):
            if p.scene_id == scene_id and p.opens_scene_id not in route:
                route.append(p.opens_scene_id)
    if len(route) != len(story.scenes):
        raise ValueError("All rooms must be reachable from the starting room")
    if any(not _ID.fullmatch(id_) for id_ in
           [*(c.id for c in story.chapters), *(s.id for s in story.scenes),
            *(i.id for i in story.items), *(p.id for p in story.puzzles),
            *(c.id for c in story.characters), *(r.id for r in story.recipes)]):
        raise ValueError("Story identifiers must be valid SCUMM identifiers")
    door_ids = {p.id: f"DoorRoute{p.id}" for p in route_puzzles}
    back_ids = {p.id: f"BackRoute{p.id}" for p in route_puzzles}
    established = [(p.legacy_route_index,p) for p in route_puzzles if p.legacy_route_index is not None]
    # Explicit aliases are durable once the author has moved an ending.
    # Older untouched documents retain their byte-compatible legacy paths.
    legacy = established or (list(enumerate(primary,1)) if tree else [])
    for index,p in legacy:
        door_ids[p.id] = "Door" if index == 1 else f"Door{index}"
        back_ids[p.id] = f"Back{index + 1}"
    exit_ids = {"Door", "Door2", "Back2", "Back3", *door_ids.values(), *back_ids.values()}
    if (exit_ids & {i.id for i in story.items}
            or any(f"DoorLocal{p.id}" in {i.id for i in story.items}
                   for p in local_puzzles)):
        raise ValueError("Story item conflicts with generated exit identifier")
    pickups_by_puzzle = {
        p.id: tuple(next(i for i in story.items if i.id == required) for required in p.requires)
        for p in route_puzzles
    }
    local_pickups = {
        p.id: tuple(next(i for i in story.items if i.id == required) for required in p.requires)
        for p in local_puzzles
    }
    if any(not p.requires and p != final for p in local_puzzles):
        raise ValueError("Local inventory lock requires at least one inventory item")
    referenced = {item for puzzle in story.puzzles for item in puzzle.requires}
    by_id = {i.id: i for i in story.items}

    def puzzle_rewards(puzzle):
        return tuple(i.id for i in story.items if i.given_by_puzzle == puzzle.id)

    def inventory_ref(item, scene_id):
        return item.id if item.scene_id == scene_id else f"{item.scene_id}::{item.id}"

    inputs = [i for recipe in story.recipes for i in recipe.ingredients]
    produced = {recipe.result_item_id for recipe in story.recipes}
    used_inventory = referenced | set(inputs) | produced | {
        item for choice in story.dialogue_choices for item in choice.requires_inventory}
    if any(i.role in ("pickup", "crafted") and i.id not in used_inventory
           and not i.keep_unreferenced for i in story.items):
        raise ValueError("Unreferenced pickup mechanics are not yet supported")

    # Side locks are native room objects, not scene transitions. Preserve
    # the room tree and author additional local UseRule targets in it.
    result = []
    endings = ()
    if local_ending:
        steps = (EndGameStep(),) if final.requires else (VoiceLineStep(None, _text(final.title)), EndGameStep())
        endings = (InteractionSequence(final.scene_id, f"DoorLocal{final.id}",
                                      "Use" if final.requires else "Open", steps,
                                      story_generated=True),)
    elif passage_ending:
        endings = (InteractionSequence(final.scene_id, door_ids[final.id], "WalkTo",
                                       (EndGameStep(),), story_generated=True),)
    pickup_number = 0
    colors = _INVENTORY_COLORS
    inventory_count = sum(i.role in ("pickup", "crafted") for i in story.items)
    # The fixture colors are not inventory slots. Reuse colors for larger
    # inventories; authored sprites still have their own distinct resources.
    # Inventory verb images use indices of the active room palette, so
    # reserve the same extended colors even in rooms without pickups.
    extra_palette = _INVENTORY_EXTRA_PALETTE[:max(0, inventory_count - len(_PICKUP_COLORS))]
    for scene_id in route:
        goal = scene_id == goal_room
        outgoing = room_exit_layout(story, scene_id, room_widths=room_widths)
        room_local_puzzles = tuple(p for p in local_puzzles if p.scene_id == scene_id)
        width = preview_room_width(story, scene_id, room_widths)
        decorations = [i for i in story.items if i.role == "decoration" and i.scene_id == scene_id]
        hotspots = [RoomHotspot(i.id, _text(i.name), _text(i.description),
                                *_item_xy(story, i.id, index, 160, 40, width), 16, 16,
                                sprite_pixels=_sprite(1, 4))
                    for index, i in enumerate(decorations)]
        actors, talk_rules = _character_dialogue_objects(story, scene_id, width)
        hotspots.extend(actors)
        for incoming, label, (x, y) in room_return_layout(story, scene_id, room_widths=room_widths):
            description = "Back to previous room."
            if classic_presentation is not None:
                description = classic_presentation.return_description
                if classic_presentation.return_label != "back":
                    if label == "back":
                        label = classic_presentation.return_label
                    else:
                        destination = next(scene.title for scene in story.scenes if scene.id == incoming.scene_id)
                        label = f"{classic_presentation.return_label}: {destination} ({incoming.title})"
            hotspots.append(RoomHotspot(back_ids[incoming.id], _text(label), _text(description),
                                        x, y, 16, 16, False,
                                        _sprite(1, 4) if (not incoming.requires
                                                          or not goal and width == 320) else _sprite(8, 1),
                                        exit_destination=incoming.scene_id,
                                        return_of=None if tree else f"{incoming.scene_id}::{door_ids[incoming.id]}"))
        room_recipes = tuple(r for r in story.recipes if by_id[r.result_item_id].scene_id == scene_id)
        room_inventory = ordered_room_inventory(story, scene_id)
        for index, item in enumerate(room_inventory):
            hotspots.append(RoomHotspot(item.id, _text(item.name), _text(item.description),
                                        *_item_xy(story, item.id, index, 200 if width == 320 else 355, 26, width),
                                        16, 16, True,
                                        _sprite(colors[pickup_number % len(colors)], 2)))
            pickup_number += 1
        for puzzle, label, (x, y) in outgoing:
            locked = bool(puzzle.requires)
            hotspots.append(RoomHotspot(door_ids[puzzle.id], _text(label),
                                        _text(puzzle.target_description or puzzle.title), x, y, 16, 16, False,
                                        _sprite(4, 1) if locked else _sprite(1, 4),
                                        open_sprite_pixels=_sprite(5, 2) if locked else None,
                                        exit_destination=puzzle.opens_scene_id))
        if room_local_puzzles:
            for index, local in enumerate(room_local_puzzles):
                x, y = automatic_position(index, 24 if width == 320 else 500, 24, width)
                hotspots.append(RoomHotspot(f"DoorLocal{local.id}", _text(local.target_label or local.title),
                                            _text(local.target_description or local.title), x, y, 16, 16,
                                            False, _sprite(4, 1),
                                            open_sprite_pixels=_sprite(5, 2) if local.requires else None))
        image = _room_image(provider, scene_id, width, goal)
        palette = image.palette
        if extra_palette:
            if len(palette) != len(_PALETTE):
                raise ValueError("Extended inventory rooms require the nine-color base palette")
            palette += extra_palette
        room = RoomAsset(
            scene_id, RoomGeometry(width, 200, 320, 200), image.pixels, palette,
            hotspots=tuple(hotspots), demo_walk_to_x=540 if width == 640 and not actors else None,
            use_rules=tuple(
                UseRule(inventory_ref(pickups_by_puzzle[p.id][0], scene_id),
                        door_ids[p.id], _text(p.title), open_target=True,
                        requires_inventory=tuple(inventory_ref(item, scene_id)
                                                 for item in pickups_by_puzzle[p.id][1:]),
                        reward_items=puzzle_rewards(p))
                for p, _, _ in outgoing if p.requires) + tuple(
                           UseRule(inventory_ref(local_pickups[p.id][0], scene_id), f"DoorLocal{p.id}",
                                   _text(p.title), open_target=True,
                                   requires_inventory=tuple(inventory_ref(item, scene_id) for item in local_pickups[p.id][1:]),
                                   reward_items=puzzle_rewards(p))
                           for p in room_local_puzzles if p.requires),
            goal_text=_text(final.title) if goal else None,
            combine_rules=tuple(CombineRule(inventory_ref(by_id[r.ingredients[0]], scene_id),
                                            inventory_ref(by_id[r.ingredients[1]], scene_id), r.result_item_id,
                                            _text(r.title)) for r in room_recipes),
            talk_rules=talk_rules,
        )
        direct = direct_answer_ids(room)
        if direct:
            room = replace(room, hotspots=tuple(
                replace(h, sprite_pixels=render_room_answer(room, h)) if h.id in direct else h
                for h in room.hotspots))
        result.append(room)
    active_speakers = {actor for room in result for dialogue in room.talk_rules
                       for _line, actor in dialogue.actor_lines}
    active_speakers.update(actor for room in result for hotspot in room.hotspots
                           for actor in hotspot.talk_actor_lines)
    if not active_speakers:
        return GameDocument(story.chapters[0].id + "Game", tuple(result), interaction_sequences=endings,
                            classic_presentation=classic_presentation)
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
                x, y = automatic_position(index, 185, 35, preview_room_width(story, scene_id, room_widths), 110)
                speaker_actors.append(ActorAsset(actor_id, figure.name, scene_id,
                                                 x, max(0, y - 40),
                                                 display_name=_text(character.name)))
    return GameDocument(story.chapters[0].id + "Game", tuple(result),
                        costumes=(figure,), actors=tuple(speaker_actors), interaction_sequences=endings,
                        classic_presentation=classic_presentation)
