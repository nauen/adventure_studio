"""Generate and recognize two original, steady markers for a device-choice test."""

from array import array
from math import cos, pi
from struct import pack
import sys

from .scumm_native_soun import NativeSoundVariant


# Both pitches come from the stock runtime replay. Note 69 through the
# authored iMUSE/OPL voice produced 217 Hz twice in ScummVM 2.8.0
# (run 47239209267), not the nominal General MIDI note frequency.
_MARKERS = (("gmd", 76, 659.25), ("adl", 69, 217.0))


def _track(note: int, gm: bool) -> bytes:
    data = b"\x00\xff\x51\x03\x07\xa1\x20"  # 120 beats per minute
    if gm:
        data += b"\x00\xc0\x50"  # GM square lead
    else:
        # Author a simple two-operator OPL voice. iMUSE's part instrument
        # event encodes the 30-byte native instrument as high/low nibbles.
        # iMUSE stores attenuation as level and inverts the two envelope
        # register bytes. Use full carrier level and a fast nonzero attack.
        instrument = bytes.fromhex("21000ff200213f0ff20001") + bytes(19)
        nibbles = bytes(component for value in instrument for component in (value >> 4, value & 15))
        # Enable the part before defining its AdLib instrument. These are
        # the two part events used by the stock small-header conversion.
        enable = bytes.fromhex("7d000000030000070f000008000000020000f7")
        data += bytes((0x00, 0xF0, len(enable))) + enable
        sysex = b"\x7d\x10\x00\x01" + nibbles + b"\xf7"
        data += bytes((0x00, 0xF0, len(sysex))) + sysex
    data += b"\x00\xb0\x07\x7f"  # explicit channel volume
    data += bytes((0x00, 0x90, note, 0x60))
    data += bytes((0x87, 0x40, 0x80, note, 0x00))  # 960 ticks, one second
    data += b"\x00\xff\x2f\x00"
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(data)) + data


def make_device_sound_probe_variants() -> tuple[NativeSoundVariant, ...]:
    return tuple(NativeSoundVariant(kind, _track(note, kind == "gmd")) for kind, note, _ in _MARKERS)


def _tone_energy(samples, rate, target):
    coefficient = 2 * cos(2 * pi * target / rate)
    before, last = 0.0, 0.0
    for sample in samples:
        before, last = last, sample + coefficient * last - before
    return max(0.0, before * before + last * last - coefficient * before * last)


def classify_device_tone(mono_s16le: bytes, sample_rate: int) -> str | None:
    if type(sample_rate) is not int or sample_rate < 2000:
        raise ValueError("Unzureichende Abtastrate für die Ton-Prüfung.")
    if len(mono_s16le) % 2 or len(mono_s16le) < sample_rate // 3:
        return None
    samples = array("h")
    samples.frombytes(mono_s16le[:sample_rate * 2])
    if sys.byteorder != "little":
        samples.byteswap()
    mean = sum(samples) / len(samples)
    centered = [sample - mean for sample in samples]
    squared = sum(sample * sample for sample in centered)
    if squared / len(samples) < 128**2:
        return None
    scores = {
        kind: max(_tone_energy(centered, sample_rate, frequency + delta)
                  for delta in (-4, -2, 0, 2, 4))
        for kind, _, frequency in _MARKERS
    }
    winner, other = sorted(scores, key=scores.get, reverse=True)
    total = squared * len(samples) / 2
    if scores[winner] >= total * 0.2 and scores[winner] >= 3 * scores[other]:
        return winner
    return None
