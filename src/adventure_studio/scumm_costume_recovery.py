"""Recover editable costume data when the current writer can preserve it."""

from .scumm_costume import (
    CostumeAnimation, CostumeAsset, CostumeDirection, CostumeFrame, CostumeLayerTrack, validate_costume,
)
from .scumm_costume_sound import costume_sound_marker
from .scumm_costume_tracks import costume_animation_slots, read_costume_tracks
from .scumm_costume_view import _picture_offsets, read_costume_picture

_DIRECTIONS = ("W", "E", "S", "N")
_STUDIO_ROLES = {4: "init", 8: "walk", 12: "stand", 16: "talk_start", 20: "talk_stop", 24: "gesture"}
# Source names are not present in the COST file. Standard roles 1–5
# follow the classic Actor defaults; legacy Studio files used 4, 8, … .
_CLASSIC_ROLES = {1: "init", 2: "walk", 3: "stand", 4: "talk_start", 5: "talk_stop"}
_ACTIONS = {0x79: "HIDE", 0x7A: "SHOW", 0x7B: "NOP", 0x7C: "COUNT"}


def recover_costume(costume: bytes, room_palette, name: str) -> CostumeAsset:
    """Rebuild frames and tracks without modifying either source or existing project."""
    payload, slots, offsets = _picture_offsets(costume)
    if not payload[7] & 0x80:
        raise ValueError("Das Kostüm spiegelt West-Bilder automatisch; der Editor kann diese Vorgabe noch nicht übernehmen.")
    if max(slots) >= len(room_palette):
        raise ValueError("Die gewählte Raumpalette enthält nicht alle im Kostüm benötigten Plätze.")
    # Retain transparent zero and all distinct local indices, even when two RGB
    # entries match. This is the existing editable 32-slot costume palette.
    palette = ((0, 0, 0),) * 16 + tuple(room_palette[i] for i in slots)
    palette += ((0, 0, 0),) * (48 - len(palette))

    frames = {}
    for limb, picture in offsets:
        image = read_costume_picture(costume, limb, picture)
        if image.advance_x or image.advance_y:
            raise ValueError("Dieses Kostümbild verwendet einen Bildvorschub, den der Editor noch nicht speichert.")
        frame = CostumeFrame(f"Bild{limb}_{picture}", image.width, image.height, image.pixels, image.x, image.y)
        frames[limb, picture] = frame

    tracks_by_slot = {slot: read_costume_tracks(costume, slot) for slot in costume_animation_slots(costume)}
    highest = max(max(limb for limb, _ in frames), max(
        (track.limb for tracks in tracks_by_slot.values() for track in tracks), default=0))
    # Keep native limb numbers, including an unused slot between used layers.
    clear_body = any(track.limb == 0 and not track.commands
                     for tracks in tracks_by_slot.values() for track in tracks)
    layers = tuple("body" if i == 0 and not clear_body else f"Ebene{i}" for i in range(highest + 1))

    def command_for(limb, command):
        if command <= 0x70:
            try:
                return frames[limb, command].id
            except KeyError as exc:
                raise ValueError("Eine Kostümspur verweist auf ein fehlendes Bild.") from exc
        if 0x71 <= command <= 0x78:
            return costume_sound_marker(command - 0x70)
        if command not in _ACTIONS:
            raise ValueError("Eine Kostümspur verwendet einen nicht darstellbaren Animationsschritt.")
        return _ACTIONS[command]

    groups = {slot // 4 for slot in tracks_by_slot}
    roles = _CLASSIC_ROLES if groups & {1, 2, 3} else _STUDIO_ROLES
    directions = {}
    for slot, tracks in tracks_by_slot.items():
        native_index, direction = divmod(slot, 4)
        if native_index == 62:
            raise ValueError("Animationsgruppe 62 ist in der klassischen Laufzeit reserviert.")
        if native_index >= 63:
            raise ValueError("Eine Animationsnummer lässt sich im Studio noch nicht ohne Umnummerierung übernehmen.")
        tracks = tuple(CostumeLayerTrack(layers[t.limb], tuple(command_for(t.limb, c) for c in t.commands), t.loop)
                       for t in tracks)
        body = next((t for t in tracks if t.layer == "body"), None)
        directions.setdefault(native_index, []).append(CostumeDirection(
            _DIRECTIONS[direction], body.commands if body else (), body.loop if body else True,
            tuple(t for t in tracks if t.layer != "body")))
    recovered = CostumeAsset(name, palette, tuple(frames.values()), tuple(
        CostumeAnimation(roles.get(index, f"Animation{index}"), tuple(group), index)
        for index, group in directions.items()), layer_order=layers)
    validate_costume(recovered)
    return recovered
