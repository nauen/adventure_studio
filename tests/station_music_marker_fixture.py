"""Small GM witness differentiating a textual MIDI marker from a v6 iMUSE marker."""
from struct import pack

from adventure_studio.music_demo import _vlq


def marker_score(marker=23, *, native=True, beat=8, note=79, channel=2):
    """Use one text-only lookalike or bounded 7-bit SysEx marker."""
    if type(marker) is not int or not 0 <= marker < 128:
        raise ValueError("An iMUSE SysEx marker must fit one MIDI data byte.")
    # 500000 microseconds per beat at 480 PPQ.
    track = bytearray(b"\x00\xff\x51\x03\x07\xa1\x20")
    track.extend(bytes((0, 0xC0 + channel, 80, 0, 0x90 + channel, note, 100)))
    track.extend(_vlq((beat - 1) * 480))
    if native:
        payload = bytes((0x7d, 0x40, 0, marker, 0xf7))
        track.extend(b"\xf0" + _vlq(len(payload)) + payload)
    else:
        text = f"cue-{marker}".encode("ascii")
        track.extend(b"\xff\x06" + _vlq(len(text)) + text)
    track.extend(_vlq((20 - beat) * 480) + bytes((0x80 + channel, note, 0)) + b"\x00\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(track)) + track
