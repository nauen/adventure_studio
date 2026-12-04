"""One workshop reaction changes when a real recipe ingredient is acquired or consumed."""
from dataclasses import replace

from adventure_studio.scumm_native_predicates import (INVENTORY_POSSESSED, InventoryCountPredicate,
                                                    NativePredicate)
from adventure_studio.scumm_project import InteractionSequence, parse_document
from adventure_studio.scumm_room_palette_actions import RoomColor
from adventure_studio.studio_project import parse_studio_project

ROOM, OBJECT, VERB = "Workshop", "Back2", "Pull"
ITEM = "Wire"
MARKER = (270, 110)
COUNT_COMPARISONS = {False: ("<=", 3), True: (">=", 4)}
COLORS = {False: (112, 80, 216), True: (232, 175, 40)}


def contract(source, *, count=False):
    story, raw = parse_studio_project(source.read_text())
    original = parse_document(raw)
    workshop = next(r for r in original.rooms if r.name == ROOM)
    index = workshop.pixels[MARKER[1] * workshop.geometry.room_width + MARKER[0]]
    assert workshop.palette[index] == (150, 110, 90)
    label = next(h.label for h in workshop.hotspots if h.pickup and h.id == ITEM)
    variants = tuple(
        InteractionSequence(ROOM, OBJECT, VERB, (RoomColor(index, *rgb),),
                            condition_native=(InventoryCountPredicate(*COUNT_COMPARISONS[owns]) if count
                                              else NativePredicate(INVENTORY_POSSESSED, ITEM, owns)))
        for owns, rgb in COLORS.items()
    )
    expected = replace(original, interaction_sequences=original.interaction_sequences + variants)
    return story, expected, index, "Anzahl im Inventar" if count else f"Im Inventar: {label} ({ITEM})"
