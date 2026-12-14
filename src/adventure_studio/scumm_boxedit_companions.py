"""Assemble original walkbox resource files from explicit companion blocks."""
from .scumm_boxedit_io import _block, _encode_block, read_boxedit


def _companion(raw: bytes | None, tag: bytes) -> bytes | None:
    if raw is None:
        return None
    if not isinstance(raw, bytes):
        raise ValueError(f"{tag.decode()} benötigt eine unveränderte Ressourcendatei.")
    kind, body, end = _block(raw, 0)
    if tag != kind or end != len(raw):
        raise ValueError(f"Die Datei muss genau einen {tag.decode()}-Block enthalten.")
    return body


def _same_or_missing(existing: bytes | None, supplied: bytes | None, tag: bytes) -> bytes | None:
    if existing is not None and supplied is not None and existing != supplied:
        raise ValueError(f"{tag.decode()} liegt doppelt mit unterschiedlichen Daten vor.")
    return existing if existing is not None else supplied


def assemble_walkbox_resources(geometry: bytes, *, route_file: bytes | None = None,
                               scale_file: bytes | None = None) -> bytes:
    """Combine file contents; never infer or silently replace a missing companion."""
    room = read_boxedit(geometry)
    if room.variant not in ("BOXD", "boxd"):
        raise ValueError("Für die Zusammenstellung wird eine BOXD- oder boxd-Geometrie benötigt.")
    route = _same_or_missing(room.matrix_bytes, _companion(route_file, b"BOXM"), b"BOXM")
    scale = _same_or_missing(room.scale_bytes, _companion(scale_file, b"SCAL"), b"SCAL")
    blocks = {b"BOXM": route, b"SCAL": scale}
    missing = [tag.decode() for tag, payload in blocks.items() if payload is None]
    if missing:
        raise ValueError("Fehlende Begleitdatei: " + " und ".join(missing) + ".")
    _, _, geometry_end = _block(geometry, 0)
    if room.variant == "boxd":
        order = (b"BOXM", b"SCAL")  # required by the named ScummC compiler reader
    else:
        order = (*room.trailing_order, *(tag for tag in blocks if tag not in room.trailing_order))
    combined = geometry[:geometry_end] + b"".join(_encode_block(tag, blocks[tag]) for tag in order)
    read_boxedit(combined)  # checks the supplied BOXM against this geometry's actual box count
    return combined


def assemble_linked_walkbox_resources(geometry: bytes, route_file: bytes | None,
                                      scale_file: bytes | None) -> bytes:
    """Convert the exact empty ScummC room default to a four-slot editor table."""
    # ScummC's room writer emits this short block only without a supplied
    # scale resource. No curve can be reconstructed if a box references one.
    if scale_file == _encode_block(b"SCAL", bytes(20)):
        resource = read_boxedit(geometry)
        if any(box.scale_word & 0x8000 for box in resource.boxes):
            raise ValueError("Eine Perspektivkurve ist in den Laufbereichen verknüpft, fehlt aber im Spielpaket.")
        scale_file = _encode_block(b"SCAL", bytes(32))
    return assemble_walkbox_resources(geometry, route_file=route_file, scale_file=scale_file)
