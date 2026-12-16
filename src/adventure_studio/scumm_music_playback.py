"""Classic v6 playback changes for a named, already running MIDI piece."""
from dataclasses import dataclass

MUSIC_PLAYBACK_ACTIONS = {
    "tempo": "Tempo eines Musikstücks ändern",
    "pitch": "Tonhöhe eines Musikstücks ändern",
    "pan": "Musikstück nach links oder rechts verschieben",
    "priority": "Vorrang eines Musikstücks ändern",
}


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
    if step.operation == "priority":
        return f"imPlayerSetPriority({player},{step.value});"
    return f"imPlayerSetTranspose({player},0,{step.value});"
