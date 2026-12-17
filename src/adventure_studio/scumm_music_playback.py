"""Classic v6 playback changes for a named, already running MIDI piece."""
from dataclasses import dataclass

from .studio_midi_tracks import _read_vlq, read_midi

MUSIC_PLAYBACK_ACTIONS = {
    "tempo": "Tempo eines Musikstücks ändern",
    "pitch": "Tonhöhe eines Musikstücks ändern",
    "detune": "Tonhöhe eines Musikstücks fein verstimmen",
    "pan": "Musikstück nach links oder rechts verschieben",
    "priority": "Vorrang eines Musikstücks ändern",
    "branch_hook": "Musik an einer Verzweigungsmarke umleiten",
}


def music_jump_hook_ids(raw: bytes) -> tuple[int, ...]:
    """One-shot classic jump events on a single standard MIDI track."""
    try:
        midi = read_midi(raw)
    except ValueError:
        return ()
    if midi.kind != 0 or midi.division & 0x8000:
        return ()
    ids = set()
    for event in midi.tracks[0].events:
        msg = event.message
        if not msg.startswith(b"\xf0"):
            continue
        _, start = _read_vlq(msg, 1)
        payload = msg[start:]
        if len(payload) != 18 or payload[:2] != b"\x7d\x30" or payload[-1] != 0xf7:
            continue
        encoded = payload[3:-1]
        if any(nibble > 15 for nibble in encoded):
            continue
        values = bytes(high * 16 + low for high, low in zip(encoded[::2], encoded[1::2]))
        ident = values[0]
        if 1 <= ident <= 127 and values[1:3] == b"\x00\x00" and int.from_bytes(values[3:5], "big") >= 1:
            ids.add(ident)
    return tuple(sorted(ids))


@dataclass(frozen=True)
class MusicPlaybackStep:
    music_id: str
    operation: str
    value: int

    def __post_init__(self):
        if not isinstance(self.music_id, str) or not self.music_id:
            raise ValueError("Bitte ein vorhandenes MIDI-Musikstück auswählen.")
        if self.operation == "tempo":
            if type(self.value) is not int or not 0 <= self.value <= 200:
                raise ValueError("Das Tempo muss zwischen 0 und 200 % liegen.")
        elif self.operation == "pitch":
            if type(self.value) is not int or not -12 <= self.value <= 12:
                raise ValueError("Das v6-Zielprofil verschiebt die Tonhöhe um bis zu eine Oktave.")
        elif self.operation == "pan":
            if type(self.value) is not int or not -64 <= self.value <= 63:
                raise ValueError("Die Stereoverschiebung muss zwischen −64 und +63 liegen.")
        elif self.operation == "detune":
            if type(self.value) is not int or not -127 <= self.value <= 127:
                raise ValueError("Die Feinstimmung braucht eine ganze Zahl zwischen −127 und 127.")
        elif self.operation == "branch_hook":
            if type(self.value) is not int or not 1 <= self.value <= 127:
                raise ValueError("Die Verzweigungsmarke muss eine ganze Zahl von 1 bis 127 sein.")
        elif self.operation == "priority":
            if type(self.value) is not int or not 0 <= self.value <= 255:
                raise ValueError("Der Musikvorrang muss zwischen 0 und 255 liegen.")
        else:
            raise ValueError("Unbekannte Änderung an einem Musikstück.")


def music_playback_command(step: MusicPlaybackStep, resolve_midi) -> str:
    player = resolve_midi(step.music_id)
    if step.operation == "tempo":
        # Classic iMUSE: one byte, 128 at normal speed. The highest
        # representable rate is 255/128, just below the displayed 200%.
        speed = min(255, (step.value * 128 + 50) // 100)
        return f"imPlayerSetSpeed({player},{speed});"
    if step.operation == "pan":
        return f"imPlayerSetPan({player},{step.value});"
    if step.operation == "detune":
        return f"imPlayerSetDetune({player},{step.value});"
    if step.operation == "branch_hook":
        return f"imPlayerSetHook({player}, 0, {step.value}, 0);"
    if step.operation == "priority":
        return f"imPlayerSetPriority({player},{step.value});"
    return f"imPlayerSetTranspose({player},0,{step.value});"
