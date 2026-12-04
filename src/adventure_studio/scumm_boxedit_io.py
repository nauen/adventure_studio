"""Read and write ScummC boxedit files and extracted v6 walkbox resources."""

from dataclasses import dataclass
from struct import Struct, error as StructError


_WALKBOX = Struct("<8hBBH")


@dataclass(frozen=True)
class BoxEditEntry:
    name: bytes
    corners: tuple[tuple[int, int], ...]
    mask: int
    flags: int
    scale_word: int


@dataclass(frozen=True)
class BoxEditResource:
    variant: str
    boxes: tuple[BoxEditEntry, ...] = ()
    reserved_zero: bytes | None = None
    matrix: tuple[tuple[int | None, ...], ...] | None = None
    matrix_bytes: bytes | None = None
    scale_bytes: bytes | None = None
    compiler_bundle: bool = False
    trailing_order: tuple[bytes, ...] = ()


def _block(raw: bytes, offset: int) -> tuple[bytes, bytes, int]:
    if len(raw) - offset < 8:
        raise ValueError("Unvollständiger BOXD-, BOXM- oder SCAL-Blockkopf")
    kind = raw[offset:offset + 4]
    size = int.from_bytes(raw[offset + 4:offset + 8], "big")
    end = offset + size
    if size < 8 or end > len(raw):
        raise ValueError("Ungültige BOXD-, BOXM- oder SCAL-Blocklänge")
    return kind, raw[offset + 8:end], end


def _boxes(kind: bytes, payload: bytes) -> tuple[tuple[BoxEditEntry, ...], bytes | None]:
    reserved = None
    offset = 0
    if kind == b"BOXD":
        count = int.from_bytes(payload[:2], "little")
        if not 1 <= count <= 255 or len(payload) != 2 + count * _WALKBOX.size:
            raise ValueError("BOXD-Anzahl stimmt nicht mit den 20-Byte-Einträgen überein")
        offset = 2 + _WALKBOX.size
        reserved = payload[2:offset]
    entries = []
    while offset < len(payload):
        name = b""
        if kind == b"boxd":
            end = offset + 1 + payload[offset]
            if end > len(payload):
                raise ValueError("Unvollständiger Walkbox-Name in boxd")
            name = payload[offset + 1:end]
            offset = end
        if offset + _WALKBOX.size > len(payload):
            raise ValueError("Unvollständiger 20-Byte-Walkbox-Eintrag")
        *coords, mask, flags, scale_word = _WALKBOX.unpack_from(payload, offset)
        corners = tuple((coords[i], coords[i + 1]) for i in range(0, 8, 2))
        entries.append(BoxEditEntry(name, corners, mask, flags, scale_word))
        offset += _WALKBOX.size
        # limit: native: v6 reserves BOXD index 0 and BOXM uses 255 as unreachable.
        if len(entries) > 254:
            raise ValueError("Walkbox-Indizes überschreiten den v6-Bereich mit reservierter Box 0")
    return tuple(entries), reserved


def decode_box_routes(payload: bytes, count: int) -> tuple[tuple[int | None, ...], ...]:
    cursor = int(payload.startswith(b"\xff"))
    rows = []
    for _ in range(count):
        row = [None] * count
        while cursor < len(payload) and payload[cursor] != 255:
            if len(payload) - cursor < 3:
                raise ValueError("Unvollständiger BOXM-Routeneintrag")
            first, last, next_hop = payload[cursor:cursor + 3]
            if not (first <= last < count and next_hop < count):
                raise ValueError("BOXM-Routeneintrag verweist auf eine unbekannte Box")
            # Stock ScummVM keeps the last matching range. The original
            # compressed bytes are preserved independently of this view.
            row[first:last + 1] = [next_hop] * (last - first + 1)
            cursor += 3
        if cursor >= len(payload):
            raise ValueError("BOXM-Zeile ohne abschließende FF-Markierung")
        rows.append(tuple(row))
        cursor += 1
    if cursor != len(payload):
        raise ValueError("BOXM enthält mehr Zeilen als BOXD-Boxen")
    return tuple(rows)


def read_boxedit(raw: bytes) -> BoxEditResource:
    """Parse checked data without applying it to, or guessing defaults for, a room."""
    if not isinstance(raw, bytes):
        raise TypeError("boxedit erwartet unveränderte Dateibytes")
    kind, payload, offset = _block(raw, 0)
    if kind == b"SCAL":
        if len(payload) != 32 or offset != len(raw):
            raise ValueError("Eigenständiges SCAL benötigt genau 32 Nutzdatenbytes")
        return BoxEditResource("SCAL", scale_bytes=payload)
    if kind not in (b"BOXD", b"boxd"):
        raise ValueError("Keine SCUMM-v6-BOXD-/boxd- oder SCAL-Datei")
    entries, reserved = _boxes(kind, payload)
    route_bytes, scale_bytes = None, None
    order = []
    while offset < len(raw):
        block_kind, body, offset = _block(raw, offset)
        if block_kind in order or block_kind not in (b"BOXM", b"SCAL"):
            raise ValueError("Doppelter oder unbekannter Block nach BOXD")
        order.append(block_kind)
        if block_kind == b"BOXM":
            route_bytes = body
        elif len(body) == 32:
            scale_bytes = body
        else:
            raise ValueError("SCAL benötigt genau 32 Nutzdatenbytes")
    matrix = decode_box_routes(route_bytes, len(entries) + 1) if route_bytes is not None else None
    return BoxEditResource(kind.decode("ascii"), entries, reserved, matrix, route_bytes,
                           scale_bytes, kind == b"boxd" and order == [b"BOXM", b"SCAL"],
                           tuple(order))


def _encode_block(kind: bytes, payload: bytes) -> bytes:
    return kind + (8 + len(payload)).to_bytes(4, "big") + payload


def write_boxedit(resource: BoxEditResource) -> bytes:
    """Serialize a resource without inventing routes or changing its original layout."""
    if resource.variant == "SCAL":
        if not isinstance(resource.scale_bytes, bytes):
            raise ValueError("Eigenständiges SCAL benötigt seine Originalbytes")
        encoded = _encode_block(b"SCAL", resource.scale_bytes)
    elif resource.variant in ("BOXD", "boxd"):
        kind = resource.variant.encode("ascii")
        # limit: native: v6 reserves BOXD index 0 and BOXM uses 255 as unreachable.
        if len(resource.boxes) > 254:
            raise ValueError("Walkbox-Indizes überschreiten den v6-Bereich mit reservierter Box 0")
        payload = bytearray()
        if kind == b"BOXD":
            if not isinstance(resource.reserved_zero, bytes) or len(resource.reserved_zero) != _WALKBOX.size:
                raise ValueError("Natives BOXD benötigt den 20-Byte-Eintrag der reservierten Box 0")
            payload.extend((len(resource.boxes) + 1).to_bytes(2, "little"))
            payload.extend(resource.reserved_zero)
        for box in resource.boxes:
            # limit: native: ScummC boxd encodes the name length in one unsigned byte.
            if not isinstance(box.name, bytes) or len(box.name) > 255 or (kind == b"BOXD" and box.name):
                raise ValueError("Walkbox-Name passt nicht zum Dateiformat")
            if kind == b"boxd":
                payload.append(len(box.name))
                payload.extend(box.name)
            if len(box.corners) != 4 or any(len(corner) != 2 for corner in box.corners):
                raise ValueError("Walkbox benötigt vier Koordinatenpaare")
            try:
                payload.extend(_WALKBOX.pack(*(v for corner in box.corners for v in corner),
                                             box.mask, box.flags, box.scale_word))
            except StructError as exc:
                raise ValueError("Walkbox-Wert passt nicht in den v6-Eintrag") from exc
        blocks = {b"BOXM": resource.matrix_bytes, b"SCAL": resource.scale_bytes}
        suffix = []
        for tag in resource.trailing_order:
            body = blocks.get(tag)
            if not isinstance(body, bytes):
                raise ValueError("Fehlende Bytes für einen angegebenen BOXM-/SCAL-Block")
            suffix.append(_encode_block(tag, body))
        encoded = b"".join((_encode_block(kind, bytes(payload)), *suffix))
    else:
        raise ValueError("Unbekanntes Walkbox-Dateiformat")
    # Verify both the raw layout and the typed view. In particular, never
    # silently discard a named box, a route matrix, or a standalone SCAL.
    if read_boxedit(encoded) != resource:
        raise ValueError("Walkbox-Daten und angegebenes Dateilayout widersprechen sich")
    return encoded
