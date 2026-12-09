"""Plan real v6 iMUSE triggers at author-selected beats without editing source MIDI."""
from collections import defaultdict
from dataclasses import dataclass
from struct import pack

from .studio_midi_tracks import MidiEvent, _read_vlq, _write_vlq, read_midi

QUEUE_MUSIC_KIND = "Musik für einen Schlag vormerken"
CLEAR_MUSIC_QUEUE_KIND = "Vorgemerkte Musikbefehle verwerfen"


MUSIC_QUEUE_VALUE_KIND = "Musikvormerkung als Spielwert speichern"
MUSIC_QUEUE_QUERIES = {
    "count": ("Anzahl der Vormerkungen", 0),
    "source": ("Auslösendes Stück der ersten Vormerkung", 1),
    "marker": ("Marke der ersten Vormerkung", 2),
}


@dataclass(frozen=True)
class SampleMusicQueueStep:
    name: str
    query: str

    def __post_init__(self):
        if not isinstance(self.query, str) or self.query not in MUSIC_QUEUE_QUERIES:
            raise ValueError("Bitte eine Abfrage zur Musikvormerkung wählen.")


@dataclass(frozen=True)
class ClearMusicQueueStep:
    """Discard pending commands without touching active MIDI players."""


@dataclass(frozen=True)
class QueueMusicStartStep:
    source: str
    music_id: str
    beat: int

    def __post_init__(self):
        if not all(isinstance(s, str) and s for s in (self.source, self.music_id)):
            raise ValueError("Bitte für beide Felder ein vorhandenes Musikstück wählen.")
        if type(self.beat) is not int or self.beat < 1:
            raise ValueError("Bitte einen Schlag ab 1 wählen.")


def _used_marker_values(track):
    for event in track.events:
        if event.message[0] == 0xF0:
            _, start = _read_vlq(event.message, 1)
            data = event.message[start:]
            if data.startswith(b"\x7d\x40") and data.endswith(b"\xf7"):
                yield from data[3:-1]


def plan_queued_music(sequences, assets):
    """Return one deterministic marker per (source, beat), plus changed export MIDIs."""
    beats_by_source = defaultdict(set)
    midi_by_id = {a.id: a.midi for a in assets}
    for sequence in sequences:
        for step in sequence.steps:
            if isinstance(step, QueueMusicStartStep):
                if step.source not in midi_by_id or step.music_id not in midi_by_id:
                    raise ValueError("Bitte für beide Felder ein vorhandenes Musikstück wählen.")
                beats_by_source[step.source].add(step.beat)
    markers, exported = {}, {}
    for source, beats in sorted(beats_by_source.items()):
        score = read_midi(midi_by_id[source])
        if score.division & 0x8000:
            raise ValueError("Diese MIDI-Datei verwendet Zeitcode statt musikalischer Schläge.")
        played = score.tracks[:1] if score.kind == 2 else score.tracks
        destination = max(range(len(played)), key=lambda index: played[index].events[-1].tick)
        track = played[destination]
        reserved = {value for t in score.tracks for value in _used_marker_values(t)}
        # MIDI SysEx has 7-bit data bytes. Existing marker IDs remain in place.
        available = iter(i for i in range(128) if i not in reserved)
        events = list(track.events)
        for beat in sorted(beats):
            tick = (beat - 1) * score.division
            if tick >= track.events[-1].tick:
                raise ValueError(f"Schlag {beat} liegt nicht vor dem Ende von {source}.")
            number = next(available, None)
            if number is None:
                raise ValueError(f"Für {source} sind alle nativen MIDI-Markennummern belegt.")
            markers[source, beat] = number
            events.append(MidiEvent(tick, bytes((0xF0, 5, 0x7D, 0x40, 0, number, 0xF7))))
        previous, payload = 0, bytearray()
        for event in sorted(events, key=lambda e: e.tick):
            payload.extend(_write_vlq(event.tick - previous))
            payload.extend(event.message)
            previous = event.tick
        chunks = [t.payload if i != destination else payload for i, t in enumerate(score.tracks)]
        exported[source] = (b"MThd\x00\x00\x00\x06" + pack(">HHH", score.kind, len(chunks), score.division)
                            + b"".join(b"MTrk" + pack(">I", len(chunk)) + chunk for chunk in chunks))
    return markers, exported
