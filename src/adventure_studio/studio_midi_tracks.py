"""Inspect and edit Standard MIDI track structure without changing source files."""
from dataclasses import dataclass
from struct import pack, unpack_from


@dataclass(frozen=True)
class MidiEvent:
    tick: int
    message: bytes  # explicit status; with size field for meta and SysEx

    @property
    def end_of_track(self):
        return self.message == b"\xff\x2f\x00"


@dataclass(frozen=True)
class MidiTrack:
    payload: bytes
    events: tuple[MidiEvent, ...]


@dataclass(frozen=True)
class MidiFile:
    kind: int
    division: int
    tracks: tuple[MidiTrack, ...]


def _read_vlq(data, start):
    value = 0
    for pos in range(start, min(start + 4, len(data))):
        byte = data[pos]
        value = (value << 7) | (byte & 127)
        if byte < 128:
            return value, pos + 1
    raise ValueError("Unvollständige oder überlange MIDI-Längenangabe.")


def _write_vlq(value):
    if not 0 <= value <= 0x0FFFFFFF:
        raise ValueError("Der Abstand zwischen zwei MIDI-Ereignissen ist nicht darstellbar.")
    buffer = [value & 127]
    while value >> 7:
        value >>= 7
        buffer.append((value & 127) | 128)
    return bytes(reversed(buffer))


def _read_track(data, number):
    pos = tick = 0
    running = None
    events = []
    while pos < len(data):
        delta, pos = _read_vlq(data, pos)
        tick += delta
        if pos >= len(data):
            raise ValueError(f"MIDI-Spur {number}: Ereignis fehlt.")
        code = data[pos]
        if code < 128:
            if running is None:
                raise ValueError(f"MIDI-Spur {number}: Running Status fehlt.")
            code = running
        else:
            pos += 1
        if 0x80 <= code <= 0xEF:
            running = code
            count = 1 if code >> 4 in (0xC, 0xD) else 2
            end = pos + count
            if end > len(data) or any(x >= 128 for x in data[pos:end]):
                raise ValueError(f"MIDI-Spur {number}: ungültige Kanaldaten.")
            message = bytes((code,)) + data[pos:end]
        elif code in (0xFF, 0xF0, 0xF7):
            running = None
            first = pos
            if code == 0xFF:
                if pos >= len(data) or data[pos] >= 128:
                    raise ValueError(f"MIDI-Spur {number}: ungültiger Meta-Typ.")
                pos += 1
            count, pos = _read_vlq(data, pos)
            end = pos + count
            if end > len(data):
                raise ValueError(f"MIDI-Spur {number}: abgeschnittene Ereignisdaten.")
            message = bytes((code,)) + data[first:end]
            if message[:2] == b"\xff\x2f":
                if count != 0 or end != len(data):
                    raise ValueError(f"MIDI-Spur {number}: ungültiges Spur-Ende.")
                events.append(MidiEvent(tick, b"\xff\x2f\x00"))
                return MidiTrack(data, tuple(events))
        else:
            raise ValueError(f"MIDI-Spur {number}: unzulässiger Status 0x{code:02X}.")
        events.append(MidiEvent(tick, message))
        pos = end
    raise ValueError(f"MIDI-Spur {number}: End-of-Track fehlt.")


def read_midi(data: bytes) -> MidiFile:
    if len(data) < 14 or not data.startswith(b"MThd\x00\x00\x00\x06"):
        raise ValueError("Keine Standard-MIDI-Datei mit vollständigem MThd-Kopf.")
    kind, count, division = unpack_from(">HHH", data, 8)
    if kind not in (0, 1, 2) or not count or (kind == 0 and count != 1):
        raise ValueError("MIDI-Typ und Spuranzahl passen nicht zusammen.")
    if division == 0 or (division & 0x8000 and
                         (division >> 8 not in (226, 227, 231, 232) or division & 0xFF == 0)):
        raise ValueError("Ungültige MIDI-Zeitbasis.")
    tracks = []
    start = 14
    for track in range(count):
        if start + 8 > len(data) or data[start:start+4] != b"MTrk":
            raise ValueError(f"MIDI-Spur {track}: MTrk-Block fehlt.")
        length, = unpack_from(">I", data, start + 4)
        after = start + 8 + length
        if after > len(data):
            raise ValueError(f"MIDI-Spur {track}: MTrk-Block ist unvollständig.")
        tracks.append(_read_track(data[start+8:after], track))
        start = after
    if start != len(data):
        raise ValueError("Nicht zugeordnete Daten nach der letzten MIDI-Spur.")
    return MidiFile(kind, division, tuple(tracks))


def midi_track_overview(raw: bytes) -> tuple[dict, ...]:
    midi = read_midi(raw)
    return tuple({
        "index": number,
        "events": len(track.events) - 1,
        "channels": sorted({(event.message[0] & 15) + 1 for event in track.events
                            if 0x80 <= event.message[0] <= 0xEF}),
        "duration_ticks": track.events[-1].tick,
    } for number, track in enumerate(midi.tracks))


def midi_playing_channels(raw: bytes) -> tuple[int, ...]:
    """List zero-based channels with note starts, regardless of file track."""
    return tuple(sorted({event.message[0] & 15
                         for track in read_midi(raw).tracks for event in track.events
                         if event.message[0] >> 4 == 9 and event.message[2] != 0}))


def edit_midi_tracks(raw: bytes, *, strip=(), merge=(), output_type=None) -> bytes:
    """Preserve original track numbers in edits; use absolute time in merges."""
    midi = read_midi(raw)
    removed, combined = tuple(strip), tuple(merge)
    visible = len(midi.tracks)
    for indices in (removed, combined):
        if (any(type(i) is not int or not 0 <= i < visible for i in indices)
                or len(set(indices)) != len(indices)):
            raise ValueError("Ungültige oder mehrfach ausgewählte MIDI-Spur.")
    if set(removed).intersection(combined):
        raise ValueError("Eine MIDI-Spur kann nicht gleichzeitig entfernt und zusammengeführt werden.")
    if len(combined) == 1:
        raise ValueError("Zum Zusammenführen mindestens zwei Spuren auswählen.")
    if midi.kind == 2 and combined:
        raise ValueError("Typ 2 enthält unabhängige Sequenzen ohne gemeinsame Zeitachse.")
    kind = midi.kind if output_type is None else output_type
    if type(kind) is not int or kind not in (0, 1, 2):
        raise ValueError("Unbekannter Standard-MIDI-Typ.")
    pending = dict(enumerate(t.payload for t in midi.tracks))

    if combined:
        # Primary selection determines the output slot and tie priority.
        target = combined[0]
        tracks = [midi.tracks[i] for i in combined]
        events = sorted((ev for track in tracks for ev in track.events[:-1]), key=lambda ev: ev.tick)
        events.append(MidiEvent(max(t.events[-1].tick for t in tracks), b"\xff\x2f\x00"))
        previous, payload = 0, bytearray()
        for event in events:
            payload.extend(_write_vlq(event.tick - previous))
            payload.extend(event.message)
            previous = event.tick
        pending[target] = bytes(payload)
        for index in combined[1:]:
            del pending[index]

    for index in removed:
        del pending[index]
    if not pending or (kind == 0 and len(pending) != 1):
        raise ValueError("Es muss eine Spur bleiben; Typ 0 erlaubt genau eine Spur.")

    return (b"MThd\x00\x00\x00\x06" + pack(">HHH", kind, len(pending), midi.division)
            + b"".join(b"MTrk" + pack(">I", len(track)) + track for track in pending.values()))
