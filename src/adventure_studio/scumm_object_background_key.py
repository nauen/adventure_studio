"""Model and preview the ScummC object `trans` background-substitution key."""

from dataclasses import replace


IMAGE_STATES = {1: "sprite_pixels", 2: "open_sprite_pixels", 3: "third_sprite_pixels"}


def validate_object_background_key(key):
    if key is not None and (type(key) is not int or not 0 <= key <= 255):
        raise ValueError("Der Palettenplatz muss eine ganze Zahl von 0 bis 255 sein.")
    return key


def compose_object_indices(room, hotspot, state, key):
    """Match ScummC's own authored-coordinate read from the static room bitmap."""
    validate_object_background_key(key)
    field = IMAGE_STATES.get(state)
    sprite = getattr(hotspot, field) if field is not None else None
    if sprite is None:
        raise ValueError("Das Objekt hat kein Bild für diesen Zustand.")
    if key is None:
        return sprite
    stride = room.geometry.room_width
    return bytes(
        room.pixels[(hotspot.y + row) * stride + hotspot.x + col] if value == key else value
        for offset, value in enumerate(sprite)
        for row, col in (divmod(offset, hotspot.width),)
    )


def _read_selection(raw, room_id, object_id):
    from .scumm_project import parse_document

    if not raw:
        raise ValueError("Bitte zuerst ein Projekt laden.")
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_id), None)
    hotspot = next((h for h in room.hotspots if h.id == object_id), None) if room else None
    if hotspot is None or hotspot.sprite_pixels is None:
        raise ValueError("Bitte ein Objekt mit einem vorhandenen Bild wählen.")
    return document, room, hotspot


def author_object_background_key(raw, room_id, object_id, key):
    from .scumm_project import canonical_json

    key = validate_object_background_key(key)
    document, room, hotspot = _read_selection(raw, room_id, object_id)
    updated = replace(hotspot, object_background_key=key)
    updated_room = replace(room, hotspots=tuple(updated if h is hotspot else h for h in room.hotspots))
    return canonical_json(replace(document, rooms=tuple(
        updated_room if r is room else r for r in document.rooms
    )))


def object_background_key_preview(raw, room_id, object_id, state, key):
    """Return original and baked images plus the factual, index-based difference."""
    from PIL import Image

    _, room, hotspot = _read_selection(raw, room_id, object_id)
    pixels = compose_object_indices(room, hotspot, state, key)
    original = getattr(hotspot, IMAGE_STATES[state])
    palette = [component for rgb in room.palette for component in rgb]

    def render(indices):
        image = Image.frombytes("P", (hotspot.width, hotspot.height), indices)
        image.putpalette(palette)
        return image.convert("RGB")

    return (render(original), render(pixels), original.count(key) if key is not None else 0)


def preserve_keyed_sprite_indices(pixels, previous_palette, current_palette):
    """Do not collapse duplicate RGB entries from a keyed authored bitmap."""
    if any(i >= len(current_palette) or previous_palette[i] != current_palette[i] for i in set(pixels)):
        raise ValueError("Das Objektbild mit Hintergrundschlüssel benötigt dieselben Palettenplätze.")
    return pixels
