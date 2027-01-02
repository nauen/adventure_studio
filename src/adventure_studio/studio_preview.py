"""Authoring-only room preview; deliberately not a SCUMM resource exporter.

Coordinates and text are read directly from the validated story. Fixture
backgrounds give immediate visual feedback even for features the bounded
native compiler cannot yet represent. The preview does not prove playability.
"""

from __future__ import annotations

import unicodedata

from .story import Item, Puzzle, Story
from .story_fixture_image import DeterministicStoryImageProvider
from .image_pipeline import ImageRequest


def _label(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.replace("ß", "ss"))
    return normalized.encode("ascii", "ignore").decode("ascii") or text


def legacy_goal_room_id(story: Story) -> str | None:
    """Only unambiguous non-start destinations use the legacy goal backdrop."""
    final = next((p for p in story.puzzles if p.id == story.final_puzzle_id), None)
    if final is None or final.opens_scene_id is None or final.opens_scene_id == story.starting_scene_id:
        return None
    if sum(p.opens_scene_id == final.opens_scene_id for p in story.puzzles) != 1:
        return None
    return final.opens_scene_id


def preview_room_width(story: Story, scene_id: str, room_widths=None) -> int:
    if scene_id not in {scene.id for scene in story.scenes}:
        raise ValueError(f"Unknown scene ID: {scene_id}")
    if room_widths is not None and scene_id in room_widths:
        return room_widths[scene_id]
    final = next((p for p in story.puzzles if p.id == story.final_puzzle_id), None)
    if final is not None and (final.opens_scene_id == scene_id
                              or final.opens_scene_id is None and final.scene_id == scene_id):
        return 320
    # Free passages need no scrolling pickup/door layout.
    return 320 if any(p.scene_id == scene_id and p.opens_scene_id is not None
                      and not p.requires for p in story.puzzles) else 640


def automatic_position(index: int, start_x: int, spacing: int, width: int,
                       preferred_y: int = 100, *, preview: bool = False) -> tuple[int, int]:
    """Preserve historical first-row positions, then use the remaining room area.

    The default layout is not a limit on authored placements. Callers still
    validate explicit coordinates against their actual target geometry.
    """
    first_row = max(0, (width - 16 - start_x) // spacing + 1)
    if index < first_row:
        return start_x + index * spacing, preferred_y
    offset = index - first_row
    columns = width // 16
    rows = tuple(y for y in range(16, 144 - 15, 16)
                 if y + 16 <= preferred_y or y >= preferred_y + 16)
    if offset >= columns * len(rows):
        if preview:
            # Preview remains editable beyond export layout capacity.
            return width, 16 + (offset // columns) * 16
        raise ValueError("Automatic placement exhausted the visible room area; author explicit positions")
    return (offset % columns) * 16, rows[offset // columns]


def rooted_room_tree(story: Story) -> bool:
    routes = tuple(p for p in story.puzzles if p.opens_scene_id is not None)
    destinations = {p.opens_scene_id for p in routes}
    return (len(routes) == len(story.scenes) - 1
            and len(destinations) == len(routes)
            and story.starting_scene_id not in destinations)


def primary_route(story: Story) -> tuple[Puzzle, ...]:
    """Deterministic simple route to the final passage, independent of list order."""
    from collections import deque

    final = next((p for p in story.puzzles if p.id == story.final_puzzle_id), None)
    if final is None or final.opens_scene_id is None:
        return ()
    pending = deque([(story.starting_scene_id, ())])
    visited = {story.starting_scene_id}
    passages = sorted((p for p in story.puzzles if p.opens_scene_id is not None),
                      key=lambda p: p.id)
    while pending:
        scene, path = pending.popleft()
        if scene == final.scene_id:
            return (*path, final)
        for passage in passages:
            if passage != final and passage.scene_id == scene and passage.opens_scene_id not in visited:
                visited.add(passage.opens_scene_id)
                pending.append((passage.opens_scene_id, (*path, passage)))
    return ()


def ordered_passages(story: Story, scene_id: str) -> tuple[Puzzle, ...]:
    primary = primary_route(story)
    return tuple(sorted((p for p in story.puzzles
                         if p.scene_id == scene_id and p.opens_scene_id is not None),
                        key=lambda p: (p not in primary, p.id)))


def ordered_room_inventory(story: Story, scene_id: str) -> tuple[Item, ...]:
    by_id = {i.id: i for i in story.items}
    if any(by_id[r.result_item_id].scene_id == scene_id for r in story.recipes):
        return tuple(i for i in story.items if i.scene_id == scene_id
                     and i.role in ("pickup", "crafted"))
    local = tuple(p for p in story.puzzles if p.scene_id == scene_id and p.opens_scene_id is None)
    required = tuple(by_id[i] for p in (*ordered_passages(story, scene_id), *local)
                     for i in p.requires)
    return tuple(dict.fromkeys(i for i in (*required, *story.items)
                               if i.scene_id == scene_id and i.role == "pickup"))


def room_exit_layout(story: Story, scene_id: str, *, preview: bool = False, room_widths=None
                     ) -> tuple[tuple[Puzzle, str, tuple[int, int]], ...]:
    """Share forward passage placement and labels with the native compiler."""
    primary = primary_route(story)
    outgoing = ordered_passages(story, scene_id)
    width = preview_room_width(story, scene_id, room_widths)
    inventory = {i.id for i in story.items if i.scene_id == scene_id
                 and i.role in ("pickup", "crafted")}
    has_recipe = any(r.result_item_id in inventory for r in story.recipes)
    start_x = 280 if width == 320 else 500 if has_recipe and len(inventory) > 5 else 450
    # Keep the primary door at its established position. Expand across
    # the same walkable row before allocating additional visible rows.
    positions = [(x, 100) for x in range(start_x, -1, -24)]
    positions.extend((x, 100) for x in range(start_x + 24, width - 15, 24))
    positions.extend((x, y) for y in range(16, 144 - 15, 16)
                     if y + 16 <= 100 or y >= 116
                     for x in range(0, width - 15, 24))
    if len(outgoing) > 1 or not rooted_room_tree(story):
        occupied = (*passage_obstacles(story, scene_id, width),
                    *(xy for _, _, xy in room_return_layout(story, scene_id, preview=preview, room_widths=room_widths)))
        positions = [(x, y) for x, y in positions
                     if all(x + 16 <= ox or ox + 16 <= x or y + 16 <= oy or oy + 16 <= y
                            for ox, oy in occupied)]
    if len(outgoing) > len(positions) and not preview:
        raise ValueError("Automatic passage placement exhausted the visible room area; author explicit positions")
    return tuple((p, p.target_label or ("the exit" if p.requires and p in primary else p.title),
                  positions[index] if index < len(positions) else (width, 100))
                 for index, p in enumerate(outgoing))


def dialogue_answer_position(index: int, preferred_y: int) -> tuple[int, int]:
    """Fill the existing right-hand answer area row by row.

    Keeping the first additional choices near the original answer area
    avoids moving them offscreen when Ego walks towards a speaker.
    Large menus requiring more than the visible area need pagination,
    not silent removal of choices.
    """
    # The first expanded root row must not overlap the original nested
    # row at y=100 (16px high). Preserve the historical initial positions.
    extra_rows = tuple(range(preferred_y - 48, 15, -24))
    rows = (preferred_y, *extra_rows,
            *range(preferred_y + 24, 129, 24), preferred_y - 24)
    positions = [(x, y) for y in rows for x in (240, 264, 288)]
    positions.extend((x, y) for y in rows for x in range(216, -1, -24))
    if index >= len(positions):
        raise ValueError("Dialogue answers exceed visible menu area; pagination is not yet supported")
    return positions[index]


def preview_positions(story: Story, scene_id: str, *, room_widths=None) -> dict[str, tuple[int, int]]:
    explicit = {p.item_id: (p.x, p.y) for p in story.placements}
    decorations = [i for i in story.items if i.scene_id == scene_id and i.role == "decoration"]
    inventory = ordered_room_inventory(story, scene_id)
    width = preview_room_width(story, scene_id, room_widths)
    positions = {item.id: (explicit[item.id] if item.id in explicit else
                           automatic_position(index, 160, 40, width, preview=True))
                 for index, item in enumerate(decorations)}
    pickup_start = 200 if width == 320 else 355
    positions.update({item.id: (explicit[item.id] if item.id in explicit else
                                automatic_position(index, pickup_start, 26, width, preview=True))
                      for index, item in enumerate(inventory) if item.role == "pickup"})
    return positions


def passage_obstacles(story: Story, scene_id: str, width: int) -> tuple[tuple[int, int], ...]:
    """Reserve actual Story-generated hotspot footprints for new branches."""
    occupied = list(preview_positions(story, scene_id, room_widths={scene_id: width}).values())
    occupied.extend(automatic_position(i, 185, 35, width, 110, preview=True)
                    for i, _ in enumerate(c for c in story.characters if c.scene_id == scene_id))
    occupied.extend(automatic_position(i, 24 if width == 320 else 500, 24, width, preview=True)
                    for i, _ in enumerate(p for p in story.puzzles
                                          if p.scene_id == scene_id and p.opens_scene_id is None))
    for dialogue in (d for d in story.dialogues if d.scene_id == scene_id):
        nodes = {n.id: n for n in story.dialogue_nodes if n.dialogue_id == dialogue.id}
        choices = {node_id: tuple(c for c in story.dialogue_choices if c.node_id == node_id)
                   for node_id in nodes}
        entry = dialogue.entry_node_id
        seen = set()
        while entry in nodes and not choices[entry] and entry not in seen:
            seen.add(entry)
            entry = nodes[entry].next_node_id
        for node_id, options in choices.items():
            for i, _ in enumerate(options):
                try:
                    occupied.append(dialogue_answer_position(i, 120 if node_id == entry else 100))
                except ValueError:
                    # An oversized dialogue stays authorable; its own export reports the limit.
                    break
    return tuple(occupied)


def room_return_layout(story: Story, scene_id: str, *, preview: bool = False, room_widths=None
                       ) -> tuple[tuple[Puzzle, str, tuple[int, int]], ...]:
    incoming = tuple(sorted((p for p in story.puzzles if p.opens_scene_id == scene_id),
                            key=lambda p: p.id))
    if rooted_room_tree(story):
        return tuple((p, "back", (120, 100)) for p in incoming
                     if len(story.scenes) > 2 or not p.requires
                     or any(f.id == story.final_puzzle_id and f.opens_scene_id is None
                            for f in story.puzzles))
    width = preview_room_width(story, scene_id, room_widths)
    occupied = list(passage_obstacles(story, scene_id, width))
    # Keep the first return near the historic location, then allocate distinct
    # clickable footprints without covering keys or authored objects.
    positions = [(x, 100) for x in sorted(range(0, width-15, 24), key=lambda x: (abs(x-120), x))]
    positions.extend((x, y) for y in range(16, 144-15, 16)
                     if y+16 <= 100 or y >= 116 for x in range(0, width-15, 24))
    result = []
    for puzzle in incoming:
        available = next(((x, y) for x, y in positions
                          if all(x+16 <= ox or ox+16 <= x or y+16 <= oy or oy+16 <= y
                                 for ox, oy in occupied)), None)
        if available is None:
            if not preview:
                raise ValueError("Automatic return placement exhausted the visible room area")
            available = (width, 100)
        occupied.append(available)
        result.append((puzzle, f"Back to {puzzle.scene_id} ({puzzle.title})", available))
    return tuple(result)


def authoring_scene_preview(story: Story, scene_id: str, *, room_widths=None
                            ) -> tuple[int, int, bytes, tuple[tuple[int, int, int], ...], tuple[tuple[str, int, int, int, int], ...]]:
    width = preview_room_width(story, scene_id, room_widths)
    height = 200
    is_goal = legacy_goal_room_id(story) == scene_id
    request = ImageRequest(f"scene-{scene_id.lower()}-{'goal' if is_goal else 'main'}",
                           f"Story scene {scene_id}", width, height)
    image = DeterministicStoryImageProvider().generate(request)
    positions = preview_positions(story, scene_id, room_widths=room_widths)
    hotspots: list[tuple[str, int, int, int, int]] = []

    def marker(label: str, x: int, y: int) -> None:
        out_of_bounds = x + 16 > width or y + 16 > height
        # In an authoring preview even an invalid *export* placement must be
        # visible and repositionable. Preserve its real coordinates in Story.
        visible_x, visible_y = min(x, width - 16), min(y, height - 16)
        suffix = " (outside export room)" if out_of_bounds else ""
        hotspots.append((_label(label) + suffix, visible_x, visible_y, 16, 16))

    for item in story.items:
        if item.id in positions:
            x, y = positions[item.id]
            marker(item.name, x, y)

    for index, actor in enumerate(c for c in story.characters if c.scene_id == scene_id):
        marker(actor.name, *automatic_position(index, 185, 35, width, 110, preview=True))

    for index, choice in enumerate(c for c in story.dialogue_choices
                                   if any(n.id == c.node_id and any(
                                       d.id == n.dialogue_id and d.scene_id == scene_id
                                       for d in story.dialogues) for n in story.dialogue_nodes)):
        # The preview annotates all choices, not just the active native stage.
        try:
            x, y = dialogue_answer_position(index, 120)
        except ValueError:
            # Keep oversized drafts visible/editable; export reports its own limits.
            x, y = width, 120
        marker(choice.text, x, y)

    for index, puzzle in enumerate(p for p in story.puzzles
                                   if p.scene_id == scene_id and p.opens_scene_id is None):
        marker(puzzle.target_label or puzzle.title, *automatic_position(index, 24 if width == 320 else 500, 24, width, preview=True))

    # Exits are editor annotations, not a compiled/simulated game state.
    for _, label, (x, y) in room_exit_layout(story, scene_id, preview=True, room_widths=room_widths):
        marker(label, x, y)
    if not rooted_room_tree(story) or any(p.id == story.final_puzzle_id and p.opens_scene_id is None
                                           for p in story.puzzles):
        for _, label, (x, y) in room_return_layout(story, scene_id, preview=True, room_widths=room_widths):
            marker(label, x, y)

    return width, height, image.pixels, image.palette, tuple(hotspots)
