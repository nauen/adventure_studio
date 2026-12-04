"""Original music cues for the Station MIDI track-preparation acceptance."""
from struct import pack

from adventure_studio.studio_midi_tracks import _write_vlq


CAPTURE_HZ = {"first": 523.251, "second": 783.991, "removed": 987.767}
TICKS = {"first": 240, "second": 960, "removed": 1680}
NOTES = {"first": 72, "second": 79, "removed": 83}


def _marker(index, cue):
    events = bytearray(b"\x00\xff\x51\x03\x07\xa1\x20" if not index else b"")
    events.extend(bytes((0, 0xC0 + index, 80)))  # standard GM square lead
    events.extend(bytes((0, 0xB0 + index, 7, 100)))
    events.extend(_write_vlq(TICKS[cue]))
    events.extend(bytes((0x90 + index, NOTES[cue], 100)))
    events.extend(_write_vlq(576))
    events.extend(bytes((0x80 + index, NOTES[cue], 0)))
    events.extend(b"\x00\xff\x2f\x00")
    return b"MTrk" + pack(">I", len(events)) + events


def station_track_source():
    header = b"MThd" + pack(">IHHH", 6, 1, len(NOTES), 480)
    return header + b"".join(_marker(index, cue) for index, cue in enumerate(NOTES))
