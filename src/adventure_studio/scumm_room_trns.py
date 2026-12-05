"""Model and inspect the native v6 room TRNS parameter, not object compositing."""

from .scumm_binary import parse_chunks


def validate_room_transparent_index(value):
    """None leaves the original compiler default; 0 is an explicit byte."""
    if value is not None and (type(value) is not int or not 0 <= value <= 255):
        raise ValueError("Der native Raumindex muss eine ganze Zahl von 0 bis 255 sein.")
    return value


def room_trns_source(value):
    value = validate_room_transparent_index(value)
    return "" if value is None else f"    trans = {value};\n"


def room_trns_from_form(value: str | None):
    """Parse a blank or explicitly entered slot without rounding or clipping."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Bitte einen ganzen Palettenplatz von 0 bis 255 angeben.")
    value = value.strip()
    if not value:
        return None
    if not (value.isascii() and value.isdecimal()):
        raise ValueError("Bitte einen ganzen Palettenplatz von 0 bis 255 angeben.")
    digits = value.lstrip("0") or "0"
    # limit: native: Classic SCUMM v6 TRNS stores one palette byte, 0 to 255.
    if len(digits) > 3:
        raise ValueError("Bitte einen ganzen Palettenplatz von 0 bis 255 angeben.")
    return validate_room_transparent_index(int(digits))


def read_classic_room_trns(chunk_bytes: bytes) -> int:
    """Inspect an isolated stock-v6 TRNS chunk emitted by pinned ScummC."""
    parsed = parse_chunks(chunk_bytes)
    if (len(parsed) != 1 or parsed[0].tag != "TRNS" or parsed[0].size != 10
            or chunk_bytes[9] != 0):
        raise ValueError("Die native Raumdatei enthält keinen gültigen Classic-v6-TRNS-Block.")
    return chunk_bytes[8]


def review_room_trns(raw: str, room: str, text: str | None):
    """Fingerprint a selected room, current project revision and reviewed value."""
    from hashlib import sha256

    if not raw or not room:
        raise ValueError("Bitte zuerst ein Projekt und einen Raum auswählen.")
    value = room_trns_from_form(text)
    return (sha256(raw.encode("utf-8")).hexdigest(), room, value)


def verify_room_trns_review(raw: str, room: str, text: str | None, checked):
    current = review_room_trns(raw,room,text)
    if not checked or tuple(checked) != current:
        raise ValueError("Bitte den aktuellen Raumindex zuerst erneut prüfen.")
    return current[2]


def selected_room_trns(raw: str, room: str):
    """Read the selected room; full domain validation happens on assignment."""
    import json

    match=next((asset for asset in json.loads(raw)["rooms"] if asset["name"]==room),None)
    if match is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    return validate_room_transparent_index(match.get("room_trns_index"))


def author_room_trns(raw: str, room: str, index):
    from dataclasses import replace
    from .scumm_project import canonical_json, parse_document

    value=validate_room_transparent_index(index)
    doc=parse_document(raw)
    match=next((asset for asset in doc.rooms if asset.name==room),None)
    if match is None:
        raise ValueError("Bitte einen vorhandenen Raum wählen.")
    edited=replace(match,room_trns_index=value)
    return canonical_json(replace(doc,rooms=tuple(edited if asset is match else asset for asset in doc.rooms)))
