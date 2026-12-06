"""Track the selected costume's current layer cursors in a read-only preview."""

from dataclasses import dataclass, replace

from .scumm_costume_tracks import _visual_frames, read_costume_tracks


@dataclass(frozen=True)
class CostumePoseLayer:
    limb: int
    frames: tuple[int, ...]
    loop: bool
    cursor: int = 0
    hidden: bool = False


def select_costume_pose(previous, costume: bytes, slot: int):
    layers = {layer.limb: layer for layer in previous}
    for track in read_costume_tracks(costume, slot):
        if not track.commands:
            layers.pop(track.limb, None)
            continue
        current = layers.get(track.limb)
        if track.commands[0] in (0x79, 0x7A):
            if current is not None:
                layers[track.limb] = replace(current, hidden=track.commands[0] == 0x79)
            continue
        frames = _visual_frames(track)
        if frames:
            layers[track.limb] = CostumePoseLayer(track.limb, frames, track.loop,
                                                 hidden=current.hidden if current else False)
        else:
            layers.pop(track.limb, None)
    return tuple(layers[limb] for limb in sorted(layers, reverse=True))


def advance_costume_pose(layers):
    # Hidden native limbs still advance their cursors; only drawing is paused.
    return tuple(replace(layer, cursor=(
        (layer.cursor + 1) % len(layer.frames) if layer.loop else min(layer.cursor + 1, len(layer.frames) - 1)))
        for layer in layers)


def visible_costume_pictures(layers):
    return tuple((layer.limb, layer.frames[layer.cursor]) for layer in layers
                 if not layer.hidden and layer.frames[layer.cursor] != 0x7B)
