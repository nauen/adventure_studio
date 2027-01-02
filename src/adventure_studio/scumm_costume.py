"""Native SCUMM-v6 COST authoring: ScummC .scost plus indexed frame bitmaps.

No runtime animation is simulated here. COUNT is a literal native costume
command; a later script must observe the actor animation counter explicitly.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .scumm_assets import _indexed_bmp
from .scumm_costume_sound import costume_sound_slot, validate_costume_sound_track

_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_DIRECTIONS = frozenset(("N", "E", "S", "W"))


@dataclass(frozen=True)
class CostumeFrame:
    id: str
    width: int
    height: int
    pixels: bytes
    offset_x: int = 0
    offset_y: int = 0
    advance_x: int = 0
    advance_y: int = 0


@dataclass(frozen=True)
class CostumeLayerTrack:
    layer: str
    commands: tuple[str, ...]  # empty explicitly clears this layer
    loop: bool = True


@dataclass(frozen=True)
class CostumeDirection:
    direction: str
    commands: tuple[str, ...]  # frame IDs, or native COUNT/SHOW/HIDE/NOP
    loop: bool = True
    layers: tuple[CostumeLayerTrack, ...] = ()


@dataclass(frozen=True)
class CostumeAnimation:
    name: str
    directions: tuple[CostumeDirection, ...]
    index: int | None = None  # native animation group independent of direction


@dataclass(frozen=True)
class CostumeAsset:
    name: str
    palette: tuple[tuple[int, int, int], ...]
    frames: tuple[CostumeFrame, ...]
    animations: tuple[CostumeAnimation, ...]
    palette_first: int = 16
    palette_last: int = 47
    layer_order: tuple[str, ...] = ("body",)  # front to back
    mirror_west: bool = False
    # Export-only absolute room indices; not part of saved Studio documents.
    export_palette_slots: tuple[int, ...] | None = None
    # Historical original imported sheet receipts, not current edited frame hashes.
    source_sheets: tuple[tuple[str,str], ...] = ()


def validate_costume(costume: CostumeAsset) -> None:
    if not _IDENTIFIER.fullmatch(costume.name):
        raise ValueError("Invalid native costume name")
    if (not isinstance(costume.source_sheets,tuple)
            or any(not isinstance(entry,tuple) or len(entry)!=2 or entry[0] not in ("walk","speech")
                   or not isinstance(entry[1],str) or not entry[1].strip() for entry in costume.source_sheets)
            or len({entry[0] for entry in costume.source_sheets})!=len(costume.source_sheets)):
        raise ValueError("Ungültige Herkunft der Figurenbildbögen.")
    if type(costume.mirror_west) is not bool:
        raise ValueError("West-Spiegelung muss ein eindeutiger Schalter sein.")
    if (type(costume.palette_first) is not int or type(costume.palette_last) is not int
        or not 0 <= costume.palette_first <= costume.palette_last <= 255):
        raise ValueError("Invalid native costume palette range")
    if len(costume.palette) <= costume.palette_last or len(costume.palette) > 256 or any(
        len(rgb) != 3 or any(type(channel) is not int or not 0 <= channel <= 255 for channel in rgb)
        for rgb in costume.palette
    ):
        raise ValueError("Invalid costume BMP palette")
    # limit: native: ScummC scc_cost.c stores one 16-bit active limb mask.
    if (type(costume.layer_order) is not tuple or not 1 <= len(costume.layer_order) <= 16
            or any(not isinstance(layer, str) or not _IDENTIFIER.fullmatch(layer) for layer in costume.layer_order)
            or len(set(costume.layer_order)) != len(costume.layer_order)):
        raise ValueError("Native COST requires one to sixteen distinct named layers")
    if not costume.frames or not costume.animations:
        raise ValueError("A native costume requires frames and animations")
    frame_ids = set()
    for frame in costume.frames:
        if not _IDENTIFIER.fullmatch(frame.id) or frame.id in frame_ids:
            raise ValueError("Duplicate or invalid costume frame ID")
        frame_ids.add(frame.id)
        if (type(frame.width) is not int or type(frame.height) is not int
            or not 1 <= frame.width <= 255 or not 1 <= frame.height <= 255
            or len(frame.pixels) != frame.width * frame.height
            or type(frame.offset_x) is not int or type(frame.offset_y) is not int
            or not -32768 <= frame.offset_x <= 32767
            or not -32768 <= frame.offset_y <= 32767):
            raise ValueError("Invalid costume frame dimensions, pixels or origin")
        if any(type(n) is not int or not -32768 <= n <= 32767 for n in (frame.advance_x, frame.advance_y)):
            raise ValueError("Der Bildvorschub muss in zwei vorzeichenbehaftete 16-Bit-Werte passen.")
        # Frame pixels are LOCAL indices into the costume's selected palette.
        # ScummC maps these entries to the v6 room palette range on import.
        if any(pixel > costume.palette_last - costume.palette_first
               for pixel in frame.pixels):
            raise ValueError("Costume frame uses a local palette index outside the COST range")
    animation_names = set()
    animation_indices = set()
    for anim in costume.animations:
        if not _IDENTIFIER.fullmatch(anim.name) or anim.name in animation_names:
            raise ValueError("Duplicate or invalid native animation name")
        animation_names.add(anim.name)
        if anim.index is not None:
            # Classic frame 62 is reserved by the target runtime. Preserve
            # old explicit four-aligned values above the compiler's range so
            # historical documents still open; they are not importable groups.
            if (type(anim.index) is not int or not 0 <= anim.index <= 252 or anim.index == 62
                    or (anim.index >= 63 and anim.index % 4) or anim.index in animation_indices):
                raise ValueError("Explicit COST animation ID must be unique and within the supported range")
            animation_indices.add(anim.index)
        if not anim.directions:
            raise ValueError("Animation requires at least one direction")
        seen_directions = set()
        for direction in anim.directions:
            if direction.direction not in _DIRECTIONS or direction.direction in seen_directions:
                raise ValueError("Duplicate or invalid costume direction")
            seen_directions.add(direction.direction)
            if not isinstance(direction.commands, tuple) or type(direction.loop) is not bool:
                raise ValueError("Animation body needs a command sequence and a Boolean loop")
            if type(direction.layers) is not tuple or not (direction.commands or direction.layers):
                raise ValueError("Animation direction requires a body or another layer")
            if any(not isinstance(track, CostumeLayerTrack) or track.layer == "body" for track in direction.layers):
                raise ValueError("Use the existing body commands to animate the body layer")
            active = set()
            tracks = ((CostumeLayerTrack("body", direction.commands, direction.loop),)
                      if direction.commands else ()) + direction.layers
            for track in tracks:
                if not isinstance(track.layer, str) or track.layer not in costume.layer_order or track.layer in active:
                    raise ValueError("Animation layer must be declared and used only once per direction")
                if type(track.commands) is not tuple or type(track.loop) is not bool:
                    raise ValueError("Animation layer requires a command sequence and a Boolean loop")
                if any(not isinstance(cmd, str) or (cmd not in frame_ids and cmd not in ("COUNT", "SHOW", "HIDE", "NOP")
                                                     and costume_sound_slot(cmd) is None)
                       for cmd in track.commands):
                    raise ValueError("Unknown native costume animation command or frame")
                validate_costume_sound_track(track.commands, track.loop)
                active.add(track.layer)


def costume_source(costume: CostumeAsset) -> str:
    validate_costume(costume)
    if costume.export_palette_slots is None:
        lines = [f"palette([{costume.palette_first}-{costume.palette_last}]);"]
    else:
        slots=costume.export_palette_slots
        if len(slots) != costume.palette_last-costume.palette_first+1 or any(type(i) is not int or not 0<=i<=255 for i in slots):
            raise ValueError("Invalid export COST palette indices")
        lines=["palette("+",".join(map(str,slots))+");"]
    if costume.mirror_west:
        lines.append("flags = FLIP;")
    lines.append("")
    for frame in costume.frames:
        move = f"    move = {{ {frame.advance_x}, {frame.advance_y} }}"
        moves = bool(frame.advance_x or frame.advance_y)
        position = f"    position = {{ {frame.offset_x}, {frame.offset_y} }}"
        lines.extend((f"picture {frame.id} = {{",
                      f'    path = "{costume.name}_{frame.id}.bmp",',
                      position + "," if moves else position,
                      *((move,) if moves else ()), "};", ""))
    lines.extend(f"limb {layer};" for layer in costume.layer_order)
    lines.append("")
    for anim in costume.animations:
        suffix = f" @ {anim.index}" if anim.index is not None else ""
        lines.append(f"anim {anim.name}{suffix} = {{")
        for direction in anim.directions:
            tracks = ((CostumeLayerTrack("body", direction.commands, direction.loop),)
                      if direction.commands else ()) + direction.layers
            clauses = ", ".join(f"{track.layer}({', '.join(track.commands)})"
                                + ("" if track.loop else " !LOOP") for track in tracks)
            lines.append(f"    {direction.direction} = {{ {clauses} }};")
        lines.extend(("};", ""))
    return "\n".join(lines)


def write_costume_sources(costume: CostumeAsset, destination: Path) -> tuple[Path, tuple[Path, ...]]:
    """Produce deterministic compiler inputs; does not claim a linked game."""
    source = costume_source(costume)
    destination.mkdir(parents=True, exist_ok=True)
    script = destination / f"{costume.name}.scost"
    script.write_text(source, encoding="utf-8")
    images = []
    frame_palette = costume.palette[costume.palette_first:costume.palette_last + 1]
    for frame in costume.frames:
        path = destination / f"{costume.name}_{frame.id}.bmp"
        path.write_bytes(_indexed_bmp(frame.width, frame.height, frame.pixels, frame_palette))
        images.append(path)
    return script, tuple(images)
