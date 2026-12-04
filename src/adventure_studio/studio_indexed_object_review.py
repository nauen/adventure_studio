"""Lossless preview and identity ticket for exact indexed object artwork."""

from dataclasses import dataclass
from hashlib import sha256

from .scumm_project import parse_document
from .studio_indexed_palette import IndexedArtwork, read_indexed_artwork


@dataclass(frozen=True)
class IndexedObjectReview:
    artwork: IndexedArtwork
    used_indices: tuple[int, ...]
    ticket: tuple[str, str, str, str, int]


def _ticket(raw, source, room_id, object_id, state):
    return (sha256(raw.encode("utf-8")).hexdigest(), sha256(source).hexdigest(),
            room_id, object_id, state)


def review_indexed_object(raw: str, source: bytes, room_id: str, object_id: str,
                          state: int) -> IndexedObjectReview:
    """Check pixel indices against the existing room, never remap by RGB."""
    if type(state) is not int or state not in (1, 2, 3):
        raise ValueError("Bitte einen Objektbild-Zustand IM01, IM02 oder IM03 wählen.")
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_id), None)
    hotspot = next((h for h in room.hotspots if h.id == object_id), None) if room else None
    if hotspot is None or hotspot.sprite_pixels is None:
        raise ValueError("Bitte ein vorhandenes Objekt mit einem Grundbild wählen.")
    if state == 3 and hotspot.open_sprite_pixels is None:
        raise ValueError("IM03 benötigt ein Objekt mit Grundbild und offenem Bild.")
    if state == 2 and (hotspot.pickup or hotspot.exit_destination is not None
                       or hotspot.talk_lines or any(r.speaker_id == hotspot.id for r in room.talk_rules)
                       or any(r.target_id == hotspot.id for r in room.use_rules)):
        raise ValueError("Eigenes IM02 benötigt ein Dekorationsobjekt ohne Use-Regel oder Ausgang.")
    artwork = read_indexed_artwork(source)
    if (artwork.width, artwork.height) != (hotspot.width, hotspot.height):
        raise ValueError(f"{room_id}/{object_id} IM0{state} benötigt {hotspot.width} × {hotspot.height} Pixel.")
    used = tuple(sorted(set(artwork.indices)))
    incompatible = [i for i in used if i >= len(room.palette) or artwork.palette[i] != room.palette[i]]
    if incompatible:
        slots = ", ".join(str(i) for i in incompatible)
        raise ValueError(f"{room_id}/{object_id}: Diese belegten Palettenplätze passen nicht zum Raum: {slots}.")
    return IndexedObjectReview(artwork, used, _ticket(raw, source, room_id, object_id, state))


def verify_indexed_object_review(raw: str, source: bytes, room_id: str, object_id: str,
                                 state: int, ticket) -> IndexedObjectReview:
    """Do not apply a preview made for another file, state or revision."""
    if not ticket or tuple(ticket) != _ticket(raw, source, room_id, object_id, state):
        raise ValueError("Bitte das aktuelle Bild für dieses Objekt und diesen Zustand zuerst erneut prüfen.")
    return review_indexed_object(raw, source, room_id, object_id, state)


def apply_indexed_object(raw: str, source: bytes, room_id: str, object_id: str,
                         state: int, ticket) -> str:
    """Adopt only a reviewed lossless sprite; leave the room palette untouched."""
    from dataclasses import replace
    from .scumm_project import canonical_json

    reviewed = verify_indexed_object_review(raw,source,room_id,object_id,state,ticket)
    doc = parse_document(raw)
    room = next(r for r in doc.rooms if r.name == room_id)
    hotspot = next(h for h in room.hotspots if h.id == object_id)
    field = ("sprite_pixels","open_sprite_pixels","third_sprite_pixels")[state-1]
    metadata = {
        field: reviewed.artwork.indices,
        "indexed_sprite_states": tuple(sorted(set(hotspot.indexed_sprite_states) | {state})),
    }
    if state == 1:
        metadata["authored_sprite"] = True
    new_hotspot = replace(hotspot,**metadata)
    new_room = replace(room,hotspots=tuple(new_hotspot if h is hotspot else h for h in room.hotspots))
    return canonical_json(replace(doc, rooms=tuple(new_room if r is room else r for r in doc.rooms)))
