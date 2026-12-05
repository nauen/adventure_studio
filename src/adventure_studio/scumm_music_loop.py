"""Finite beats-based room music loops on the native v6 iMUSE player."""
from dataclasses import dataclass

from .studio_midi_tracks import read_midi

MUSIC_LOOP_KIND = "Musikphrase wiederholen"
MUSIC_LOOP_CLEAR_KIND = "Musikphrase freigeben"


@dataclass(frozen=True)
class MusicLoopStep:
    repetitions: int
    first_beat: int
    after_beat: int

    def __post_init__(self):
        if type(self.repetitions) is not int or not 1 <= self.repetitions <= 32767:
            raise ValueError("Musikphrase benötigt 1–32767 zusätzliche Wiederholungen.")
        if (type(self.first_beat) is not int or type(self.after_beat) is not int
                or not 1 <= self.first_beat < self.after_beat):
            raise ValueError("Musikphrase benötigt einen späteren Endschlag als den Startschlag.")


@dataclass(frozen=True)
class ClearMusicLoopStep:
    """Let the currently playing track continue without further repeats."""


def music_loop_arguments(step: MusicLoopStep, midi: bytes) -> tuple[int, int, int, int, int]:
    """Translate the score's beats to iMUSE's fixed 480-tick coordinates."""
    score = read_midi(midi)
    if score.division & 0x8000:
        raise ValueError("Diese MIDI-Datei verwendet Zeitcode statt musikalischer Schläge.")
    first = (step.first_beat - 1) * score.division
    after = (step.after_beat - 1) * score.division
    tracks = score.tracks[:1] if score.kind == 2 else score.tracks
    if after >= max(track.events[-1].tick for track in tracks):
        raise ValueError("Der Endschlag der Musikphrase muss vor dem Ende der Raummusik liegen.")
    first_beat, first_tick = divmod(first, 480)
    after_beat, after_tick = divmod(after, 480)
    if first_beat + 1 >= after_beat:
        raise ValueError("Die Musikphrase ist für iMUSE zu kurz; wähle einen späteren Endschlag.")
    if after_beat >= 32767:
        raise ValueError("Die Position überschreitet den nativen iMUSE-Schlagbereich.")
    return step.repetitions, first_beat + 1, first_tick, after_beat + 1, after_tick
