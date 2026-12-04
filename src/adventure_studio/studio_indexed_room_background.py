"""Preserve an artist's palette slots when importing an indexed backdrop."""
from dataclasses import dataclass, replace
from hashlib import sha256

from .scumm_project import canonical_json, parse_document
from .studio_indexed_palette import IndexedArtwork, read_indexed_artwork
from .studio_sequences import validate_background_width


@dataclass(frozen=True)
class IndexedBackgroundPreview:
    project: str
    artwork: IndexedArtwork
    ticket: tuple[str, str, str, bool]
    changed_slots: tuple[int, ...]
    protected_slots: tuple[int, ...]


def _padded_zplanes(room, width):
    old_width = room.geometry.room_width
    if width == old_width:
        return room.zplanes
    padding = bytes(width - old_width)
    return tuple(replace(plane, pixels=b"".join(
        plane.pixels[y:y + old_width] + padding
        for y in range(0, len(plane.pixels), old_width))) for plane in room.zplanes)


def prepare_indexed_background(raw, room_name, source, expand=False):
    """Build the exact candidate without moving existing room object slots."""
    if type(expand) is not bool:
        raise ValueError("Ungültige Breitenoption.")
    document = parse_document(raw)
    room = next((item for item in document.rooms if item.name == room_name), None)
    if room is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    artwork = read_indexed_artwork(source)
    width = room.geometry.room_width
    if artwork.height != room.geometry.room_height or (artwork.width != width and not expand):
        raise ValueError(f"Der Raum benötigt {width} × {room.geometry.room_height} Pixel.")
    if artwork.width != width:
        validate_background_width(width, artwork.width)
    protected = {0} | {index for hotspot in room.hotspots for sprite in
                       (hotspot.sprite_pixels, hotspot.open_sprite_pixels, hotspot.third_sprite_pixels)
                       if sprite is not None for index in sprite}
    palette = artwork.palette + room.palette[len(artwork.palette):]
    conflicts = sorted(index for index in protected if palette[index] != room.palette[index])
    if conflicts:
        raise ValueError("Bild würde geschützte Raum-/Objektfarben ändern: "
                         + ", ".join(str(index) for index in conflicts)
                         + ". Palettenplätze zuerst anpassen oder den RGB-Import verwenden.")
    changed = tuple(i for i, value in enumerate(palette)
                    if i >= len(room.palette) or room.palette[i] != value)
    new = replace(room, geometry=replace(room.geometry, room_width=artwork.width),
                  palette=palette, pixels=artwork.indices, authored_background=True,
                  zplanes=_padded_zplanes(room, artwork.width))
    canonical = canonical_json(replace(document, rooms=tuple(
        new if item is room else item for item in document.rooms)))
    ticket = (sha256(raw.encode("utf-8")).hexdigest(), sha256(source).hexdigest(),
              room_name, expand)
    return IndexedBackgroundPreview(canonical, artwork, ticket, changed, tuple(sorted(protected)))


def apply_indexed_background(raw, room_name, source, expand, ticket):
    """Only apply the exact source, room and project shown in the preview."""
    digest = (sha256(raw.encode("utf-8")).hexdigest(), sha256(source).hexdigest(), room_name, expand)
    if not ticket or tuple(ticket) != digest:
        raise ValueError("Bitte das aktuelle Bild für diesen Raum zuerst erneut prüfen.")
    return prepare_indexed_background(raw, room_name, source, expand).project
