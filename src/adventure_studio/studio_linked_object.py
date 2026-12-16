"""Recover a linked object's complete visible image set into an existing hotspot."""
from dataclasses import dataclass, replace
from hashlib import sha256
from struct import iter_unpack

from PIL import Image

from .scumm_assets import MAX_OBJECT_IMAGE_STATE, ObjectImageState
from .scumm_binary import parse_chunks
from .scumm_object_background_key import compose_object_indices
from .scumm_project import canonical_json, parse_document
from .scumm_room_bitmap import _object_frames, _one, object_frame_image
from .scumm_zplane_decode import decode_zplane
from .studio_object_initial_image import selected_room_object


@dataclass(frozen=True)
class ObjectAppearance:
    frames: tuple[tuple[Image.Image, tuple[bytes, ...], tuple[int, int]], ...]
    dimensions: tuple[int, int]


def _header(resource):
    image = _one(parse_chunks(resource.data), "OBIM")
    head = _one(image.children, "IMHD")
    return resource.data[head.offset + 8:head.end]


def linked_object_choices(rows):
    names = {}
    for row in rows:
        if row.tag == "OBCD" and row.in_room:
            control = _one(parse_chunks(row.data), "OBCD")
            info = control.find("CDHD")
            labels = control.find("OBNA")
            if len(info) == len(labels) == 1 and info[0].size >= 10:
                identifier = int.from_bytes(row.data[info[0].offset + 8:info[0].offset + 10], "little")
                label = row.data[labels[0].offset + 8:labels[0].end].split(b"\0", 1)[0].decode("cp850")
                if label.isprintable():
                    names[row.room, identifier] = label
    choices = []
    for row in rows:
        if row.tag != "OBIM" or not row.in_room:
            continue
        header = _header(row)
        if len(header) < 18 or not int.from_bytes(header[2:4], "little"):
            continue
        identifier = int.from_bytes(header[:2], "little")
        label = names.get((row.room, identifier), f"Objekt {identifier}")
        room = row.room_name or f"Raum {row.room}"
        choices.append((f"{label} · {room} · {identifier}", row.key))
    return choices


def read_linked_object(rows, key):
    row, width, height, frames = _object_frames(rows, key)
    states = sorted(frames)
    if not states or states != list(range(1, len(states) + 1)) or len(states) > MAX_OBJECT_IMAGE_STATE:
        raise ValueError("Das Objekt benötigt eine lückenlose klassische Objektbildfolge.")
    header = _header(row)
    offsets = tuple(iter_unpack("<hh", header[18:]))
    if len(offsets) != len(states):
        raise ValueError("Die native Bildfolge enthält nicht genau einen Anlaufpunkt pro Bild.")
    result = []
    for state, point in zip(states, offsets, strict=True):
        image = object_frame_image(rows, key, state)
        frame = frames[state]
        depth = [child for child in frame.children if child.tag.startswith("ZP")]
        # limit: native: SCUMM v6 ZP01–ZP04 (docs/SCUMM_V6_CAPABILITIES.md, R07).
        if len(depth) > 4 or [chunk.tag for chunk in depth] != [f"ZP{i:02}" for i in range(1, len(depth) + 1)]:
            raise ValueError("Die Objektbilder benötigen unterstützte Tiefenmasken ab Ebene 1 ohne Lücken.")
        masks = tuple(decode_zplane(row.data[chunk.offset:chunk.end], width, height).pixels for chunk in depth)
        result.append((image, masks, point))
    return ObjectAppearance(tuple(result), (width, height))


def _preview(raw, room_id, object_id, rows, key):
    document, room, target = selected_room_object(raw, room_id, object_id)
    if target is None:
        raise ValueError("Bitte zuerst ein Zielobjekt im visuellen Raumeditor wählen.")
    appearance = read_linked_object(rows, key)
    if appearance.dimensions != (target.width, target.height):
        raise ValueError(f"Die Bildfolge benötigt dieselbe Größe wie das Zielobjekt: {target.width} × {target.height}.")
    updated = target
    offsets = {state: (x, y) for state, x, y in target.image_walk_points}
    for state, (image, masks, point) in enumerate(appearance.frames, 1):
        pixels = image.tobytes()
        palette = image.getpalette()
        if any(index >= len(room.palette) or tuple(palette[3 * index:3 * index + 3]) != room.palette[index]
               for index in set(pixels)):
            raise ValueError(f"Bild {state}: Belegte Palettenplätze passen nicht zum Zielraum.")
        updated = updated.with_image_state(state, ObjectImageState(pixels, masks))
        if (target.object_background_key is not None
                and compose_object_indices(room, updated, state, target.object_background_key) != pixels):
            raise ValueError(f"Bild {state}: Der Hintergrund-Farbplatz des Zielobjekts würde das Bild verändern.")
        if point != (0, 0):
            if not (0 <= target.x + point[0] < room.geometry.room_width
                    and 0 <= target.y + point[1] < room.geometry.room_height):
                raise ValueError(f"Bild {state}: Der übernommene Anlaufpunkt liegt außerhalb des Zielraums.")
            offsets[state] = point
        else:
            offsets.pop(state, None)
    affected = set(range(1, len(appearance.frames) + 1))
    updated = replace(updated, authored_sprite=True, image_walk_points=tuple((s, *p) for s, p in sorted(offsets.items())),
                      indexed_sprite_states=tuple(sorted(set(target.indexed_sprite_states) | affected)))
    new_room = replace(room, hotspots=tuple(updated if hotspot is target else hotspot for hotspot in room.hotspots))
    saved = canonical_json(replace(document, rooms=tuple(new_room if old is room else old for old in document.rooms)))
    parse_document(saved)
    return appearance, saved


def preview_linked_object(raw, room_id, object_id, rows, key):
    appearance, saved = _preview(raw, room_id, object_id, rows, key)
    images = [(image.convert("RGB"), f"Bild {n} · {len(masks)} Tiefenmasken · Anlaufpunkt {x:+d}, {y:+d}")
              for n, (image, masks, (x, y)) in enumerate(appearance.frames, 1)]
    count = len(images)
    token = _ticket(raw, room_id, object_id, rows, key, saved)
    return images, (f"{count} Objektbilder samt Tiefenmasken und Anlaufpunkten geprüft. "
                    "Weitere Zielbilder, die Position des Objekts und seine Spiellogik bleiben erhalten."), token


def _ticket(raw, room_id, object_id, rows, key, saved):
    selected, = (row for row in rows if row.key == key and row.tag == "OBIM" and row.in_room)
    return (sha256(raw.encode()).hexdigest(), room_id, object_id, key, sha256(selected.data).hexdigest(),
            sha256(saved.encode()).hexdigest())


def apply_linked_object(raw, room_id, object_id, rows, key, ticket):
    if not ticket:
        raise ValueError("Bitte zuerst die aktuelle Objektbildfolge prüfen.")
    _, saved = _preview(raw, room_id, object_id, rows, key)
    if ticket != _ticket(raw, room_id, object_id, rows, key, saved):
        raise ValueError("Bitte die aktuelle Objektbildfolge für dieses Zielobjekt erneut prüfen.")
    return saved
