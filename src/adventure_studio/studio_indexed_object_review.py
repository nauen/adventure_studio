"""Lossless preview and identity ticket for exact indexed object artwork."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from zipfile import BadZipFile, ZipFile
from zlib import error as InflateError

from PIL import Image

from .scumm_assets import MAX_OBJECT_IMAGE_STATE, ObjectImageState
from .scumm_project import parse_document
from .studio_indexed_palette import IndexedArtwork, read_indexed_artwork


@dataclass(frozen=True)
class IndexedObjectReview:
    artwork: IndexedArtwork
    used_indices: tuple[int, ...]
    ticket: tuple[str, str, str, str, int]
    masks: tuple[bytes, ...] | None = None


_MAX_PACKAGE_BYTES = 64 * 1024 * 1024
_MASK_PIXELS = bytes(int(value == 255) for value in range(256))


def _ticket(raw, source, room_id, object_id, state):
    return (sha256(raw.encode("utf-8")).hexdigest(), sha256(source).hexdigest(),
            room_id, object_id, state)


def _read_graphics_package(source, expected_size):
    """Read only the exact, portable image-and-mask format written by Studio."""
    try:
        if len(source) > _MAX_PACKAGE_BYTES:
            raise ValueError("Das Objektgrafikpaket ist zu groß.")
        with ZipFile(BytesIO(source)) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            masks = [name for name in names if name != "objektbild.png"]
            if (names.count("objektbild.png") != 1
                    or sorted(masks) != [f"ZP{index:02}.png" for index in range(1, len(masks) + 1)]):
                raise ValueError("Das ZIP benötigt objektbild.png und lückenlose Tiefenmasken ab ZP01.")
            # limit: native: SCUMM v6 ZP01–ZP04 (docs/SCUMM_V6_CAPABILITIES.md, R07).
            if len(masks) > 4:
                raise ValueError("Dieses Projektformat unterstützt bis zu vier Tiefenmasken pro Objektbild.")
            if sum(entry.file_size for entry in entries) > _MAX_PACKAGE_BYTES:
                raise ValueError("Das Objektgrafikpaket ist zu groß.")
            image = archive.read("objektbild.png")
            if not image.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Das Objektgrafikpaket benötigt ein PNG-Objektbild.")
            planes = []
            for name in sorted(masks):
                with Image.open(BytesIO(archive.read(name)), formats=["PNG"]) as mask:
                    if mask.mode not in ("1", "L") or mask.size != expected_size or getattr(mask, "n_frames", 1) != 1:
                        raise ValueError(f"{name} benötigt eine schwarzweiße PNG-Datei in exakter Objektgröße.")
                    pixels = mask.convert("L").tobytes()
                    if not set(pixels) <= {0, 255}:
                        raise ValueError(f"{name} darf nur schwarze oder weiße Maskenpixel enthalten.")
                    planes.append(pixels.translate(_MASK_PIXELS))
            return image, tuple(planes)
    except (BadZipFile, InflateError, RuntimeError, NotImplementedError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Das Objektgrafikpaket konnte nicht gelesen werden.") from error


def review_indexed_object(raw: str, source: bytes, room_id: str, object_id: str,
                          state: int) -> IndexedObjectReview:
    """Check pixel indices against the existing room, never remap by RGB."""
    if type(state) is not int or not 1 <= state <= MAX_OBJECT_IMAGE_STATE:
        raise ValueError("Bitte einen gültigen Objektbild-Zustand wählen.")
    document = parse_document(raw)
    room = next((r for r in document.rooms if r.name == room_id), None)
    hotspot = next((h for h in room.hotspots if h.id == object_id), None) if room else None
    if hotspot is None or hotspot.sprite_pixels is None:
        raise ValueError("Bitte ein vorhandenes Objekt mit einem Grundbild wählen.")
    if state == 3 and hotspot.open_sprite_pixels is None:
        raise ValueError("IM03 benötigt ein Objekt mit Grundbild und offenem Bild.")
    if state > 3 and hotspot.image_state(state - 1) is None:
        raise ValueError(f"Zuerst Bildzustand {state - 1} hinzufügen.")
    if state == 2 and hotspot.open_sprite_pixels is None and (hotspot.pickup or hotspot.exit_destination is not None
                       or hotspot.talk_lines or any(r.speaker_id == hotspot.id for r in room.talk_rules)
                       or any(r.target_id == hotspot.id for r in room.use_rules)):
        raise ValueError("Eigenes IM02 benötigt ein Dekorationsobjekt ohne Use-Regel oder Ausgang.")
    image, masks = (_read_graphics_package(source, (hotspot.width, hotspot.height))
                    if source.startswith(b"PK\x03\x04") else (source, None))
    artwork = read_indexed_artwork(image)
    if (artwork.width, artwork.height) != (hotspot.width, hotspot.height):
        raise ValueError(f"{room_id}/{object_id} IM0{state} benötigt {hotspot.width} × {hotspot.height} Pixel.")
    used = tuple(sorted(set(artwork.indices)))
    incompatible = [i for i in used if i >= len(room.palette) or artwork.palette[i] != room.palette[i]]
    if incompatible:
        slots = ", ".join(str(i) for i in incompatible)
        raise ValueError(f"{room_id}/{object_id}: Diese belegten Palettenplätze passen nicht zum Raum: {slots}.")
    return IndexedObjectReview(artwork, used, _ticket(raw, source, room_id, object_id, state), masks)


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
    current = hotspot.image_state(state)
    masks = reviewed.masks if reviewed.masks is not None else (current.masks if current else ())
    new_hotspot = hotspot.with_image_state(state, ObjectImageState(reviewed.artwork.indices, masks))
    new_hotspot = replace(new_hotspot, authored_sprite=hotspot.authored_sprite or state == 1,
                          indexed_sprite_states=tuple(sorted(set(hotspot.indexed_sprite_states) | {state})))
    new_room = replace(room,hotspots=tuple(new_hotspot if h is hotspot else h for h in room.hotspots))
    result = canonical_json(replace(doc, rooms=tuple(new_room if r is room else r for r in doc.rooms)))
    parse_document(result)
    return result
