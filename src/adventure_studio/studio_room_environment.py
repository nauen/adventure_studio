"""One reviewed import of SCUMM v6 room artwork and its walking geometry."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
from zipfile import BadZipFile, ZipFile
from zlib import error as InflateError

from PIL import Image

from .scumm_assets import ZPlane, _validate_stock_v6_zplanes
from .scumm_project import parse_document
from .studio_indexed_palette import IndexedArtwork
from .studio_indexed_room_background import prepare_indexed_background
from .scumm_boxedit_io import read_boxedit
from .studio_walkbox_exchange import _checked_document, _exchange_candidate


_PACKAGE_BYTES = 64 * 1024 * 1024
_BINARY_MASK = bytes(int(value == 255) for value in range(256))
_BACKGROUND = "hintergrund.png"
_WALKBOXES = "laufbereiche.box"


@dataclass(frozen=True)
class RoomEnvironmentPreview:
    project: str
    artwork: IndexedArtwork
    mask_count: int
    walkbox_count: int | None
    ticket: tuple[str, str, str]


def _identity(raw, room_name, source):
    return sha256(raw.encode("utf-8")).hexdigest(), room_name, sha256(source).hexdigest()


def _read_environment(raw, room_name, source):
    try:
        if len(source) > _PACKAGE_BYTES:
            raise ValueError("Das Raumumgebungspaket ist zu groß.")
        with ZipFile(BytesIO(source)) as archive:
            entries = archive.infolist()
            if sum(entry.file_size for entry in entries) > _PACKAGE_BYTES:
                raise ValueError("Das Raumumgebungspaket ist zu groß.")
            names = [entry.filename for entry in entries]
            masks = sorted(name for name in names if name not in (_BACKGROUND, _WALKBOXES))
            if (names.count(_BACKGROUND) != 1 or names.count(_WALKBOXES) > 1
                    or masks != [f"ZP{i:02}.png" for i in range(1, len(masks) + 1)]):
                raise ValueError("Das ZIP benötigt hintergrund.png und lückenlose Tiefenmasken ab ZP01.")
            # limit: native: Gdi::getZPlanes in stock ScummVM v6 (docs/SCUMM_V6_CAPABILITIES.md, R06).
            if len(masks) > 4:
                raise ValueError("SCUMM v6 unterstützt im Spiel nur die Tiefenmasken ZP01 bis ZP04.")
            background = archive.read(_BACKGROUND)
            if not background.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Der Hintergrund im Paket muss ein indiziertes PNG sein.")
            art = prepare_indexed_background(raw, room_name, background)
            size = art.artwork.width, art.artwork.height
            planes = []
            for index, name in enumerate(masks, 1):
                with Image.open(BytesIO(archive.read(name)), formats=["PNG"]) as mask:
                    if mask.mode not in ("1", "L") or mask.size != size or getattr(mask, "n_frames", 1) != 1:
                        raise ValueError(f"{name} benötigt eine schwarzweiße PNG-Datei in der Raumgröße.")
                    pixels = mask.convert("L").tobytes()
                    if not set(pixels) <= {0, 255}:
                        raise ValueError(f"{name} darf nur schwarze oder weiße Maskenpixel enthalten.")
                    planes.append(ZPlane(index, pixels.translate(_BINARY_MASK)))
            box_bytes = archive.read(_WALKBOXES) if _WALKBOXES in names else None
            return art, tuple(planes), box_bytes
    except (BadZipFile, InflateError, RuntimeError, NotImplementedError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Das Raumumgebungspaket konnte nicht gelesen werden.") from error


def preview_environment(raw: str, room_name: str, source: bytes) -> RoomEnvironmentPreview:
    art, masks, box_bytes = _read_environment(raw, room_name, source)
    doc = parse_document(art.project)
    room = replace(next(item for item in doc.rooms if item.name == room_name), zplanes=masks)
    box_count = None
    if box_bytes is not None:
        boxes = read_boxedit(box_bytes)
        if boxes.variant == "SCAL":
            raise ValueError("Das Paket benötigt vollständige Laufbereiche mit Routen und Perspektive.")
        room = _exchange_candidate(room, boxes)
        box_count = len(room.walkboxes)
    _validate_stock_v6_zplanes(room)
    if any(box.mask > len(masks) for box in room.walkboxes):
        raise ValueError("Eine zugewiesene Laufbereichsmaske fehlt im Paket.")
    return RoomEnvironmentPreview(_checked_document(doc, room), art.artwork, len(masks), box_count,
                                  _identity(raw, room_name, source))


def apply_environment(raw: str, room_name: str, source: bytes, ticket) -> str:
    if not ticket or tuple(ticket) != _identity(raw, room_name, source):
        raise ValueError("Bitte das Paket für diesen Raum zuerst erneut prüfen.")
    return preview_environment(raw, room_name, source).project
