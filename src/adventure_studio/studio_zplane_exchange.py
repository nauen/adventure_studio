"""Review a ScummC ZP0n file and adopt only the explicitly selected room mask."""

from dataclasses import dataclass
from hashlib import sha256
from math import isfinite

from .scumm_project import parse_document
from .scumm_zplane_decode import ZPlaneMask, decode_zplane
from .studio_sequences import ZPlaneDraft, commit_room_zplane_draft

ZPlaneTicket = tuple[str, int, int, str, int, str | None]


@dataclass(frozen=True)
class ZPlaneReview:
    mask: ZPlaneMask
    summary: str
    ticket: ZPlaneTicket | None
    draft: ZPlaneDraft | None


def _integer(value):
    if type(value) not in (int, float) or not isfinite(value) or int(value) != value:
        raise ValueError("Für Breite und Höhe ganze Pixelzahlen angeben.")
    return int(value)


def review_zplane_exchange(raw, room_name, target_index, source, width, height, use_room) -> ZPlaneReview:
    room = next((r for r in parse_document(raw).rooms if r.name == room_name), None) if raw else None
    room_size = (room.geometry.room_width, room.geometry.room_height) if room else None
    if use_room:
        if room_size is None:
            raise ValueError("Bitte einen Raum wählen oder die Maße der nativen Maske direkt eingeben.")
        dimensions = room_size
    else:
        dimensions = (_integer(width), _integer(height))
    mask = decode_zplane(source, *dimensions)
    prefix = f"ZP{mask.index:02d}: {mask.width} × {mask.height} Pixel, {mask.pixels.count(1)} verdeckend."
    if room_size != dimensions or type(target_index) is not int or not 1 <= target_index <= 9:
        return ZPlaneReview(mask, prefix + " Die Bild-Downloads sind bereit; keine Raummaske geändert.", None, None)
    if target_index > len(room.zplanes) + 1:
        return ZPlaneReview(mask, prefix + " Raumebenen müssen ab 1 aufeinanderfolgen.", None, None)
    before = room.zplanes[target_index-1].pixels if target_index <= len(room.zplanes) else None
    stamp = sha256(before).hexdigest() if before is not None else None
    ticket = (sha256(source).hexdigest(), *dimensions, room.name, target_index, stamp)
    draft = (room.name, target_index, before, mask.pixels)
    operation = "ersetzt die gespeicherte Ebene" if before is not None else "legt eine neue Ebene an"
    return ZPlaneReview(mask, f"{prefix} {room.name} / ZP{target_index:02d}: Übernehmen {operation}. "
                             "Noch nicht übernommen.", ticket, draft)


def apply_zplane_exchange(raw, room_name, target_index, source, width, height, use_room, ticket):
    verified = review_zplane_exchange(raw, room_name, target_index, source, width, height, use_room)
    # A previous review must still match the exact input and target. Other
    # rooms and unrelated edits do not invalidate this narrowly scoped approval.
    if verified.draft is None or verified.ticket is None or verified.ticket != ticket:
        raise ValueError("Quelle oder Ziel hat sich geändert. Bitte erneut prüfen.")
    return commit_room_zplane_draft(raw, verified.draft)
