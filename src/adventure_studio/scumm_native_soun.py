"""Pack device-specific SCUMM v6 sound variants without transcoding them.

SOUN, MIDI, SOU and SBL layouts follow the pinned ScummC soun.c.
SPK references the supplied SPK payload (the upstream writer instead
uses the VOC filename in that branch). This module validates containers,
not whether a given track can play on its named device.
"""

from dataclasses import dataclass
from struct import pack, unpack_from


_DEVICE_TAGS = (
    ("adl", b"ADL "), ("rol", b"ROL "), ("gmd", b"GMD "),
    ("voc", b"SBL "), ("spk", b"SPK "),
)
_KINDS = frozenset(kind for kind, _ in _DEVICE_TAGS) | {"midi"}
_VOC_110 = b"Creative Voice File\x1a\x1a\x00\x0a\x01\x29\x11"
_ASSEMBLED = {b"SOUN", b"SOU ", b"MIDI", *(tag for _, tag in _DEVICE_TAGS)}


@dataclass(frozen=True)
class NativeSoundVariant:
    kind: str
    data: bytes


def _chunk(tag: bytes, payload: bytes) -> bytes:
    size = 8 + len(payload)
    if size > 0xFFFFFFFF:
        raise ValueError(f"{tag.decode('ascii').strip()} überschreitet die native Chunk-Größe.")
    return pack(">4sI", tag, size) + payload


def _payload(kind: str, data: bytes) -> bytes:
    if data[:4] in _ASSEMBLED:
        raise ValueError("Bereits verpackte SOUN-Ressourcen dürfen nicht verschachtelt werden.")
    if kind in {"midi", "gmd"} and (len(data) < 14 or not data.startswith(b"MThd\x00\x00\x00\x06")):
        raise ValueError(f"{kind.upper()} erwartet eine Standard-MIDI-Datei mit MThd-Kopf.")
    if kind == "voc":
        if len(data) <= len(_VOC_110) or not data.startswith(_VOC_110):
            raise ValueError("VOC benötigt einen Creative-Voice-Kopf (1.10) und Audiodaten.")
        return b"AUhd\0\0\0\x03\0\0\x80" + _chunk(b"AUdt", data[len(_VOC_110):])
    return data


def pack_native_soun(variants: tuple[NativeSoundVariant, ...]) -> bytes:
    """Return one resource whose playable alternative is chosen by the interpreter."""
    if not variants:
        raise ValueError("Mindestens eine Tonvariante auswählen.")
    selections = {}
    for variant in variants:
        if not isinstance(variant, NativeSoundVariant) or variant.kind not in _KINDS:
            raise ValueError("Unbekanntes Format für die Tonvariante.")
        if variant.kind in selections:
            raise ValueError(f"Tonvariante {variant.kind.upper()} wurde doppelt zugewiesen.")
        if not isinstance(variant.data, bytes) or not variant.data:
            raise ValueError(f"Die Quelle der Tonvariante {variant.kind.upper()} ist leer.")
        selections[variant.kind] = variant.data
    if "midi" in selections:
        if len(selections) != 1:
            raise ValueError("Einzel-MIDI ist exklusiv; für Gerätealternativen General MIDI auswählen.")
        return _chunk(b"SOUN", _chunk(b"MIDI", _payload("midi", selections["midi"])))
    wrapped = (_chunk(tag, _payload(kind, selections[kind]))
               for kind, tag in _DEVICE_TAGS if kind in selections)
    return _chunk(b"SOUN", _chunk(b"SOU ", b"".join(wrapped)))


def _chunks(data: bytes):
    offset = 0
    while offset < len(data):
        if len(data) - offset < 8:
            raise ValueError("Unvollständige SOUN-Teilblock-Länge.")
        tag, size = unpack_from(">4sI", data, offset)
        if size < 8 or size > len(data) - offset:
            raise ValueError("Ungültige SOUN-Teilblock-Länge.")
        yield tag, data[offset + 8:offset + size]
        offset += size


def _single(data: bytes, context: str):
    chunks = iter(_chunks(data))
    first = next(chunks, None)
    if first is None or next(chunks, None) is not None:
        raise ValueError(context + " erwartet genau einen Teilblock.")
    return first


def unpack_native_soun(data: bytes) -> tuple[NativeSoundVariant, ...]:
    """Decode canonical ScummC v6 packaging without normalizing unrelated formats."""
    if not isinstance(data, bytes):
        raise ValueError("SOUN benötigt binäre Daten.")
    tag, body = _single(data, "SOUN")
    if tag != b"SOUN":
        raise ValueError("Keine eigenständige SOUN-Ressource.")
    tag, payload = _single(body, "SOUN")
    if tag == b"MIDI":
        result = (NativeSoundVariant("midi", payload),)
    elif tag == b"SOU ":
        tag_to_kind = {value: key for key, value in _DEVICE_TAGS}
        parts = []
        for part, asset in _chunks(payload):
            kind = tag_to_kind.get(part)
            if kind is None:
                raise ValueError(f"Unbekannter SOUN-Teilblock: {part!r}.")
            if kind == "voc":
                head = b"AUhd\0\0\0\x03\0\0\x80"
                if not asset.startswith(head):
                    raise ValueError("VOC-Teilblock enthält keinen unveränderten ScummC-AUhd-Kopf.")
                audt, waveform = _single(asset[len(head):], "VOC")
                if audt != b"AUdt":
                    raise ValueError("VOC-Teilblock enthält keinen AUdt-Datenblock.")
                asset = _VOC_110 + waveform
            parts.append(NativeSoundVariant(kind, asset))
        result = tuple(parts)
    else:
        raise ValueError("SOUN erwartet MIDI oder SOU als Geräte-Container.")
    if pack_native_soun(result) != data:
        raise ValueError("SOUN-Varianten haben nicht die kanonische ScummC-Reihenfolge.")
    return result

def scummvm_sound_resource(data: bytes) -> bytes:
    """Adapt only size fields for the stock v6 resource reader at link time.

    ScummC's standalone writer includes each eight-byte chunk header. Inside
    SOUN the stock reader instead advances by the stored length plus eight.
    With the literal ScummC lengths it skips the next alternative's tag.
    The outer SOUN still includes its header; the authored samples stay exact.
    """
    variants = unpack_native_soun(data)

    def sized_payload(tag, payload):
        return pack(">4sI", tag, len(payload)) + payload

    if variants[0].kind == "midi":
        return _chunk(b"SOUN", sized_payload(b"MIDI", variants[0].data))
    by_kind = dict(_DEVICE_TAGS)
    children = []
    for item in variants:
        if item.kind == "voc":
            audio = item.data[len(_VOC_110):]
            # Stock SBL consumes a type-1, uncompressed PCM block directly.
            if (len(audio) < 7 or audio[0] != 1 or audio[5] != 0
                    or not 3 <= int.from_bytes(audio[1:4], "little") <= len(audio) - 4):
                raise ValueError("Für v6-SBL wird ein unkomprimierter VOC-PCM-Block benötigt.")
            payload = b"AUhd\0\0\0\x03\0\0\x80" + sized_payload(b"AUdt", audio)
        else:
            payload = item.data
        children.append(sized_payload(by_kind[item.kind], payload))
    return _chunk(b"SOUN", sized_payload(b"SOU ", b"".join(children)))


def unpack_linked_sound(data: bytes) -> tuple[NativeSoundVariant, ...]:
    """Recover the original inputs from a standalone or Studio-linked SOUN."""
    if not isinstance(data, bytes):
        raise ValueError("SOUN benötigt binäre Daten.")
    tag, body = _single(data, "SOUN")
    if tag != b"SOUN" or len(body) < 8:
        raise ValueError("Keine vollständige SOUN-Ressource.")
    tag, size = unpack_from(">4sI", body)
    if size != len(body) - 8:
        return unpack_native_soun(data)

    def convert_parts(payload):
        offset = 0
        while offset < len(payload):
            if len(payload) - offset < 8:
                raise ValueError("Unvollständige Länge des Geräte-Tonblocks.")
            part, amount = unpack_from(">4sI", payload, offset)
            end = offset + 8 + amount
            if end > len(payload):
                raise ValueError("Geräte-Tonblock endet außerhalb der Ressource.")
            asset = payload[offset + 8:end]
            if part == b"SBL ":
                # The eleven-byte Creative Voice preamble stays unchanged.
                if len(asset) < 19:
                    raise ValueError("Unvollständiger VOC-Teilblock.")
                subtag, wave = unpack_from(">4sI", asset, 11)
                if subtag != b"AUdt" or wave != len(asset) - 19:
                    raise ValueError("VOC-Teilblock enthält keine passende AUdt-Länge.")
                asset = asset[:11] + _chunk(subtag, asset[19:])
            yield _chunk(part, asset)
            offset = end

    contents = body[8:]
    if tag == b"SOU ":
        contents = b"".join(convert_parts(contents))
    canonical = _chunk(b"SOUN", _chunk(tag, contents))
    variants = unpack_native_soun(canonical)
    if scummvm_sound_resource(canonical) != data:
        raise ValueError("SOUN verwendet kein belegtes v6-Geräteformat.")
    return variants
