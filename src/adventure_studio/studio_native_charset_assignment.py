"""Lossless project assignment and the pre-link glyph coverage check."""

from base64 import b64decode, b64encode
from binascii import Error as Base64Error
from dataclasses import dataclass
from hashlib import sha256

from .localization import CharsetPlan
from .scumm_native_charset import parse_scummc_charset

_MAX_CHAR_BYTES = 33 + 256 * (8 + (255 * 255 * 4 + 7) // 8)


@dataclass(frozen=True)
class NativeCharsetAssignment:
    char_bytes: bytes
    special_mapping: tuple[tuple[str, int], ...]


def _validate_mapping(value):
    # limit: domain: the Studio custom map is bijective in its reserved byte range 128–253, not the native font size.
    if (len(value) > 126
            or any(not isinstance(char, str) or len(char) != 1 or ord(char) <= 126
                   or type(slot) is not int or not 128 <= slot < 254 for char, slot in value)
            or len(dict(value)) != len(value)
            or len({slot for _, slot in value}) != len(value)):
        raise ValueError("Die Schrift-Zuordnung muss eindeutige Sonderzeichen und Slots (128–253) enthalten.")


def encode_charset_assignment(assignment: NativeCharsetAssignment) -> dict:
    _validate_mapping(assignment.special_mapping)
    if type(assignment.char_bytes) is not bytes or len(assignment.char_bytes) > _MAX_CHAR_BYTES:
        raise ValueError("Ungültige Größe für eine SCUMM-v6-Schrift.")
    parse_scummc_charset(assignment.char_bytes)
    return {
        "charset_b64": b64encode(assignment.char_bytes).decode("ascii"),
        "sha256": sha256(assignment.char_bytes).hexdigest(),
        "mapping": dict(sorted(assignment.special_mapping)),
    }


def decode_charset_assignment(data: dict) -> NativeCharsetAssignment:
    if (not isinstance(data, dict) or set(data) != {"charset_b64", "sha256", "mapping"}
            or not isinstance(data["charset_b64"], str)
            or not isinstance(data["mapping"], dict)
            or len(data["charset_b64"]) > 4 * ((_MAX_CHAR_BYTES + 2) // 3)):
        raise ValueError("Ungültige gespeicherte Schrift-Zuordnung.")
    try:
        raw = b64decode(data["charset_b64"], validate=True)
    except (ValueError, Base64Error) as error:
        raise ValueError("Ungültige gespeicherte CHAR-Daten.") from error
    if data["sha256"] != sha256(raw).hexdigest():
        raise ValueError("SHA-256 der gespeicherten Schrift stimmt nicht.")
    assignment = NativeCharsetAssignment(raw, tuple(sorted(data["mapping"].items())))
    encode_charset_assignment(assignment)
    return assignment


def verify_custom_charset_for_export(assignment: NativeCharsetAssignment, plan: CharsetPlan) -> bytes:
    """Check stock visible ASCII and the complete generated language/voice plan."""
    _validate_mapping(assignment.special_mapping)
    font = parse_scummc_charset(assignment.char_bytes)
    mapping = dict(assignment.special_mapping)
    for char, slot in plan.extra_glyphs:
        if mapping.get(char) != slot:
            raise ValueError(f"U+{ord(char):04X} benötigt im aktuellen Sprachplan Slot 0x{slot:02X}.")
    extended = {slot for _, slot in plan.extra_glyphs}
    slots = set(range(32, 127)) | extended
    missing = [
        f"0x{slot:02X}" for slot in sorted(slots)
        if slot >= len(font.glyphs) or font.glyphs[slot] is None
        or (slot in extended and not any(font.glyphs[slot].pixels))
    ]
    if missing:
        raise ValueError("Der Spielschrift fehlen erforderliche Glyphen in Slot(s): " + ", ".join(missing))
    return assignment.char_bytes
