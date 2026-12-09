"""Small GM witness differentiating a textual MIDI marker from a v6 iMUSE marker."""
from struct import pack

from adventure_studio.music_demo import _vlq


def marker_score(marker=23, *, native=True):
    """Use one text-only lookalike or bounded 7-bit SysEx marker at beat 8."""
    if type(marker) is not int or not 0 <= marker < 128:
        raise ValueError("An iMUSE SysEx marker must fit one MIDI data byte.")
    # Program on channel 2; 500000 microseconds per beat at 480 PPQ.
    track = bytearray(b"\x00\xff\x51\x03\x07\xa1\x20\x00\xc2\x50\x00\x92\x4f\x64")
    track.extend(_vlq(7 * 480))
    if native:
        payload = bytes((0x7d, 0x40, 0, marker, 0xf7))
        track.extend(b"\xf0" + _vlq(len(payload)) + payload)
    else:
        text = f"cue-{marker}".encode("ascii")
        track.extend(b"\xff\x06" + _vlq(len(text)) + text)
    track.extend(_vlq(8 * 480) + b"\x82\x4f\x00\x00\xff\x2f\x00")
    return b"MThd" + pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + pack(">I", len(track)) + track
