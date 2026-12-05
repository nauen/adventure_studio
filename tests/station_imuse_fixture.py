"""Generate an original repeating test phrase with a clear later pitch marker."""
import struct
import sys
from pathlib import Path

from adventure_studio.music_demo import _vlq


def original_music_level_phrase() -> bytes:
    track = bytearray()

    def event(delta: int, *message: int):
        track.extend(_vlq(delta))
        track.extend(message)

    event(0, 0xFF, 0x51, 3, 0x07, 0xA1, 0x20)  # 120 beats per minute
    event(0, 0xC0, 19)  # Sustained General MIDI church organ, zero-based
    # Compare identical pitch, gate and velocity in all level windows.
    # An unambiguous octave change at second 16 reveals a replay from the start.
    for beat in range(48):
        note = 60 if beat < 32 else 72
        event(0 if beat == 0 else 96, 0x90, note, 100)
        event(384, 0x80, note, 0)
    event(96, 0xFF, 0x2F, 0)
    return (b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480)
            + b"MTrk" + struct.pack(">I", len(track)) + track)


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(original_music_level_phrase())
