"""Export-only per-costume indices into room palettes (classic COST)."""
from dataclasses import replace
from functools import lru_cache

from .scumm_cue_condition import walk_cue_actions


@lru_cache(maxsize=32)
def _overlay_used(step,palette,cycles):
    from .studio_screen_overlay import overlay_indices
    return frozenset(overlay_indices(step,palette,cycles))


def pack_local_costumes(document, *, fit_costume=None):
    """Reuse exact colors, then allocate unused slots only where COST is worn.

    A classic COST stores 32 absolute room palette indices. It does not
    require every costume to reuse the same 32 indices in every room.
    Authored room pixels, animated/writable slots and carried icon colors
    are never repainted. Only exported room palettes receive new RGBs.
    The optional selected-costume fit is a *review* operation, never used
    by the normal exporter. It may return adjusted local COST colors when
    the exact native bank is full; callers must explicitly adopt them.
    """
    from .scumm_project import (
        ActorCostumeStep, ActorPaletteStep, ActorTalkColorStep,
        PlaceActorAtObjectStep, TransferActorZClipStep, SwitchPlayerStep, DrawScreenRectangleStep,
    )
    from .scumm_room_palette_actions import RoomColor, RoomLight, RoomPaletteTransfer
    from .scumm_palette_transition import RoomPaletteTransition
    from .scumm_room_shadow import RoomShadowStep
    from .scumm_room_notice import RoomNoticeStep
    from .scumm_charset_switch import TextCharsetColorsStep
    from .studio_screen_overlay import ScreenOverlayStep

    all_rooms={room.name for room in document.rooms}
    rooms_by_actor={a.id:{a.room} for a in document.actors}
    costumes_by_actor={a.id:{a.costume} for a in document.actors}
    owner_steps=[(owner,step) for owner in (*document.interaction_sequences,*document.room_cues)
                 for step in walk_cue_actions((*owner.steps,*getattr(owner,"on_cancel",())))]
    for owner,step in owner_steps:
        if isinstance(step,SwitchPlayerStep) and step.actor_id in rooms_by_actor:
            rooms_by_actor[step.actor_id]=set(all_rooms)
        elif isinstance(step,(TransferActorZClipStep,PlaceActorAtObjectStep)) and step.actor_id in rooms_by_actor:
            # Shared routes/background game cues can put an actor in a
            # different room than the sequence's static owner. Be safe:
            # moving actors' wardrobe colors are available in every room.
            rooms_by_actor[step.actor_id]=set(all_rooms)
        elif isinstance(step,ActorCostumeStep) and step.actor_id in costumes_by_actor:
            costumes_by_actor[step.actor_id].add(step.costume)
    locations={}
    for actor,names in costumes_by_actor.items():
        for name in names:locations.setdefault(name,set()).update(rooms_by_actor[actor])
    if document.ego_costume is not None:locations[document.ego_costume]=set(all_rooms)
    for _owner,step in owner_steps:
        if isinstance(step,ActorCostumeStep) and step.actor_id not in rooms_by_actor:
            locations.setdefault(step.costume,set()).update(all_rooms)

    # Inventory sprites may be carried into every room, even where their
    # source object is not placed. Their original indices must remain safe.
    inventory={index for room in document.rooms for h in room.hotspots if h.pickup
               for _,image in h.image_states() for index in image.pixels}
    used={}
    dynamic={}
    palettes={}
    for room in document.rooms:
        name=room.name
        colors=list(room.palette)
        palettes[name]=colors
        dynamic[name]={i for cycle in room.palette_cycles for i in range(cycle.first,cycle.last+1)}
        dynamic[name].update(i for variant in room.palette_sets for i,_ in variant.changes)
        used[name]=set(range(17))|{255}|inventory|set(room.pixels)
        if room.room_trns_index is not None:
            used[name].add(room.room_trns_index)
            dynamic[name].add(room.room_trns_index)
        used[name].update(i for h in room.hotspots for _,image in h.image_states() for i in image.pixels)
    for owner,step in owner_steps:
        targets=all_rooms if getattr(owner,"scope",None)=="game" else {owner.room}
        targets=targets & all_rooms
        indices=set()
        if isinstance(step,ScreenOverlayStep):
            original=next((room for room in document.rooms if room.name==owner.room),None)
            if original is not None:
                # The overlay compiler maps RGBA using the authored room
                # palette, before linked COST palettes are written.
                indices.update(_overlay_used(step,original.palette,original.palette_cycles))
            # A screen image reads the existing palette. It must reserve its
            # indices against recoloring but an exact matching COST color is
            # safe at the same slot. Do not mark an immutable read as a write.
            for name in targets:used[name].update(indices)
            continue
        elif isinstance(step,RoomColor):indices.add(step.index)
        elif isinstance(step,(RoomLight,RoomPaletteTransition)):indices.update(range(step.first,step.last+1))
        elif isinstance(step,RoomPaletteTransfer):
            indices.update((step.source,step.target))
        elif isinstance(step,ActorPaletteStep) and step.color is not None:indices.add(step.color)
        elif isinstance(step,ActorTalkColorStep):indices.add(step.color)
        elif isinstance(step,DrawScreenRectangleStep) and step.palette_index is not None:indices.add(step.palette_index)
        elif isinstance(step,RoomNoticeStep) and step.color_index is not None:indices.add(step.color_index)
        elif isinstance(step,TextCharsetColorsStep):indices.update(step.palette_indices)
        elif isinstance(step,RoomShadowStep):
            indices.update(range(step.first_color,step.last_color+1))
            if step.source_window is None:indices.update(range(256))
            else:indices.update(range(step.source_window[0],step.source_window[1]+1))
        # Dynamic reads are also contractually observable. If present,
        # reserve the whole authored bank rather than guess their value.
        elif type(step).__name__=="SamplePaletteColorStep":
            indices.update(range(256))
        for name in targets:dynamic[name].update(indices)
    for name in all_rooms:used[name].update(dynamic[name])

    packed={}
    # First allocate the costume which must work in the widest room set.
    # Room-local costumes can reuse slots in other, disjoint locations.
    ordered=sorted((c for c in document.costumes if c.name in locations),
                   key=lambda c:(-len(locations[c.name]),c.name))
    for costume in ordered:
        if (costume.palette_first,costume.palette_last)!=(16,47):
            raise ValueError("Native Actor palette composition requires 16..47 COST slots")
        targets=locations[costume.name]
        lookup=[16]*32
        local_palette=list(costume.palette)
        colors={i:costume.palette[costume.palette_first+i]
                for i in sorted({i for frame in costume.frames for i in frame.pixels if i})}
        for local,rgb in colors.items():
            matching=next((slot for slot in range(17,255)
                           if all(slot not in dynamic[n] and slot<len(palettes[n]) and palettes[n][slot]==rgb for n in targets)),None)
            slot=matching if matching is not None else next(
                (slot for slot in range(17,255) if all(slot not in used[n] for n in targets)),None)
            if slot is None and costume.name==fit_costume:
                # The exact native bank is exhausted. For this explicit
                # review only, reuse the nearest stable RGB which is
                # actually common to all rooms wearing this costume.
                first=min(targets)
                candidates=[i for i in range(17,min(255,len(palettes[first])))
                            if all(i not in dynamic[n] and i<len(palettes[n])
                                   and palettes[n][i]==palettes[first][i] for n in targets)]
                if candidates:
                    slot=min(candidates,key=lambda i:(sum((a-b)**2 for a,b in
                                 zip(rgb,palettes[first][i])),i))
                    rgb=palettes[first][slot]
                    local_palette[costume.palette_first+local]=rgb
            if slot is None:
                raise ValueError("Native room palette has no free COST color slots in "+", ".join(sorted(targets)))
            lookup[local]=slot
            for name in targets:
                palettes[name].extend([(0,0,0)]*max(0,slot+1-len(palettes[name])))
                palettes[name][slot]=rgb;used[name].add(slot)
        packed[costume.name]=replace(costume,palette=tuple(local_palette),export_palette_slots=tuple(lookup))
    return (tuple(replace(room,palette=tuple(palettes[room.name])) for room in document.rooms),
            tuple(packed.get(costume.name,costume) for costume in document.costumes))
