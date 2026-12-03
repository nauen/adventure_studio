"""Adapt unsigned mono 8-bit PCM to the ScummC raw2voc VOC block layout."""
from dataclasses import dataclass


_HEADER = b"Creative Voice File\x1a\x1a\x00\x0a\x01\x29\x11"
_MAX_BLOCK_SIZE = (1 << 24) - 1


@dataclass(frozen=True)
class NativeVocEncoding:
    data: bytes
    requested_hz: int
    native_hz: float


def encode_raw_pcm(payload: bytes, sample_rate: int = 22050) -> NativeVocEncoding:
    """Pack one uncompressed VOC sound-data block without resampling the input."""
    if not isinstance(payload, bytes):
        raise TypeError("PCM-Daten müssen unveränderte Bytes sein.")
    if not payload:
        raise ValueError("Keine PCM-Daten vorhanden.")
    if len(payload) + 2 > _MAX_BLOCK_SIZE:
        raise ValueError("PCM-Daten sind zu groß für den 24-Bit-VOC-Block von raw2voc.")
    if type(sample_rate) is not int or not 1 <= sample_rate <= 65535:
        raise ValueError("Die PCM-Abtastrate muss eine ganze Zahl im ScummC-Bereich sein.")
    period = 1_000_000 // sample_rate
    if not 1 <= period <= 256:
        raise ValueError("Diese Abtastrate lässt sich im ein Byte großen VOC-Zeitwert nicht darstellen.")
    block = b"\x01" + (len(payload) + 2).to_bytes(3, "little")
    data = _HEADER + block + bytes((256 - period, 0)) + payload + b"\x00"
    return NativeVocEncoding(data, sample_rate, 1_000_000 / period)
