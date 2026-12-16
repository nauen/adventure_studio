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


MUSIC_JUMP_KIND = "Musik zu Schlag springen"
MUSIC_RESUME_KIND = "Musik bei Schlag fortsetzen"

MUSIC_WAIT_KIND = "Auf Musikschlag warten"
MUSIC_POSITION_LABELS = {"jump": MUSIC_JUMP_KIND, "resume": MUSIC_RESUME_KIND,
                         "wait": MUSIC_WAIT_KIND}
MUSIC_POSITION_KINDS = tuple(MUSIC_POSITION_LABELS.values())


@dataclass(frozen=True)
class MusicPositionStep:
    operation: str
    beat: int
    music_id: str | None = None

    def __post_init__(self):
        if self.operation not in MUSIC_POSITION_LABELS:
            raise ValueError("Unbekannter Wechsel der Musikposition.")
        if type(self.beat) is not int or self.beat < 1:
            raise ValueError("Die Musikposition benötigt einen Schlag ab 1.")


def music_beat_coordinates(midi: bytes, *beats: int) -> tuple[tuple[int, int], ...]:
    """Translate score beats to the stock iMUSE player's fixed 480 ticks."""
    score = read_midi(midi)
    if score.division & 0x8000:
        raise ValueError("Diese MIDI-Datei verwendet Zeitcode statt musikalischer Schläge.")
    tracks = score.tracks[:1] if score.kind == 2 else score.tracks
    limit = max(track.events[-1].tick for track in tracks)
    positions = []
    for beat in beats:
        absolute = (beat - 1) * score.division
        if not 0 <= absolute < limit:
            raise ValueError("Der Schlag muss vor dem Ende der Raummusik liegen.")
        native_beat, tick = divmod(absolute, 480)
        if native_beat >= 32767:
            raise ValueError("Die Position überschreitet den nativen iMUSE-Schlagbereich.")
        positions.append((native_beat + 1, tick))
    return tuple(positions)


def music_loop_arguments(step: MusicLoopStep, midi: bytes) -> tuple[int, int, int, int, int]:
    (first_beat, first_tick), (after_beat, after_tick) = music_beat_coordinates(
        midi, step.first_beat, step.after_beat)
    if first_beat + 1 >= after_beat:
        raise ValueError("Die Musikphrase ist für iMUSE zu kurz; wähle einen späteren Endschlag.")
    return step.repetitions, first_beat, first_tick, after_beat, after_tick
