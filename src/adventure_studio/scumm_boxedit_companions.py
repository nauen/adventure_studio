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

# ScummC v6 writes this exact triplet when no walkbox inputs are supplied.
# Its 2x2 dummy is not an authored walking area: importing it would switch
# the Studio from unconstrained movement to walking inside that tiny box.
_SCUMMC_DEFAULT_BOXD = bytes.fromhex(
    "424f5844000000320200008300830083008300830083008300830000ff00"
    "020002000400020004000400020004000000ff00"
)
_SCUMMC_DEFAULT_BOXM = _encode_block(b"BOXM", bytes.fromhex("000000ff010101ff"))
_SCUMMC_DEFAULT_SCAL = _encode_block(b"SCAL", bytes(20))


def is_scummc_default_walkbox_bundle(geometry: bytes, route_file: bytes | None,
                                      scale_file: bytes | None) -> bool:
    return (geometry, route_file, scale_file) == (
        _SCUMMC_DEFAULT_BOXD, _SCUMMC_DEFAULT_BOXM, _SCUMMC_DEFAULT_SCAL
    )
