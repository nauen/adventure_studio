"""Normal Studio actions for one channel of an already playing MIDI piece."""
from dataclasses import dataclass

from .studio_midi_tracks import midi_playing_channels


MUSIC_PART_ACTIONS = {
    "level": "MIDI-Kanal leiser oder lauter stellen",
    "off": "MIDI-Kanal stummschalten",
    "on": "MIDI-Kanal wieder einschalten",
}


def part_target(music_id: str, channel: int) -> str:
    return f"{channel}:{music_id}"


def part_label(music_id: str, channel: int) -> str:
    return f"{music_id} · MIDI-Kanal {channel + 1}"


def part_choices(assets):
    options = []
    for asset in assets:
        try:
            channels = midi_playing_channels(asset.midi)
        except ValueError:
            # Previously accepted assets remain loadable. Only a verifiable
            # channel in the selected score can become an action target.
            continue
        options.extend((part_label(asset.id, channel), part_target(asset.id, channel)) for channel in channels)
    return options


@dataclass(frozen=True)
class MusicPartStep:
    music_id: str
    channel: int
    operation: str
    percent: int | None = None

    def __post_init__(self):
        if (not isinstance(self.music_id, str) or not self.music_id
                or type(self.channel) is not int or not 0 <= self.channel <= 15):
            raise ValueError("Bitte einen MIDI-Kanal im Musikstück wählen.")
        if not isinstance(self.operation, str) or self.operation not in MUSIC_PART_ACTIONS:
            raise ValueError("Unbekannte Aktion für einen MIDI-Kanal.")
        if self.operation == "level":
            if type(self.percent) is not int or not 0 <= self.percent <= 100:
                raise ValueError("Die MIDI-Kanal-Lautstärke muss zwischen 0 und 100 % liegen.")
        elif self.percent is not None:
            raise ValueError("Ein- und Ausschalten benötigen keine Lautstärke.")


def music_part_command(step: MusicPartStep, resolve_midi) -> str:
    player = resolve_midi(step.music_id)
    if step.operation == "level":
        return f"imPlayerSetPartVolume({player},{step.channel},{(step.percent * 127 + 50) // 100});"
    return f"imPlayerSetOnOff({player},{step.channel},{int(step.operation == 'on')});"
