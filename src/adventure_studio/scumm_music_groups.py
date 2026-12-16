"""Named v6 iMUSE groups for MIDI players, separate from effects and voices."""
from dataclasses import dataclass
from unicodedata import category


GROUP_COUNT = 8
ASSIGN_MUSIC_GROUP = "Musikstück einer Gruppe zuordnen"
SET_MUSIC_GROUP_LEVEL = "Lautstärke einer Musikgruppe ändern"
SET_MUSIC_GROUP_CAPACITY = "Gleichzeitige Stücke einer Musikgruppe begrenzen"

MUSIC_GROUP_ACTIONS = (ASSIGN_MUSIC_GROUP, SET_MUSIC_GROUP_LEVEL, SET_MUSIC_GROUP_CAPACITY)


def group_target(slot: int) -> str:
    return f"music-group:{slot}"


def target_group(value: str) -> int:
    if isinstance(value, str):
        for slot in range(GROUP_COUNT):
            if value == group_target(slot):
                return slot
    raise ValueError("Eine vorhandene Musikgruppe auswählen.")


def _label(value: str) -> str:
    if (not isinstance(value, str) or not value.strip()
            or any(category(character).startswith("C") for character in value)):
        raise ValueError("Eine Musikgruppe braucht einen sichtbaren Namen.")
    return value.strip()


@dataclass(frozen=True)
class MusicGroup:
    label: str
    slot: int

    def __post_init__(self):
        object.__setattr__(self, "label", _label(self.label))
        if type(self.slot) is not int or not 0 <= self.slot < GROUP_COUNT:
            raise ValueError("SCUMM v6 bietet acht Musikgruppen.")


def add_music_group(groups: tuple[MusicGroup, ...], label: str) -> tuple[MusicGroup, ...]:
    label = _label(label)
    slots = {group.slot for group in groups}
    if label.casefold() in {group.label.casefold() for group in groups}:
        raise ValueError(f"Die Musikgruppe „{label}“ gibt es bereits.")
    slot = next((index for index in range(GROUP_COUNT) if index not in slots), None)
    if slot is None:
        raise ValueError("Alle acht von SCUMM v6 unterstützten Musikgruppen sind belegt.")
    return (*groups, MusicGroup(label, slot))


@dataclass(frozen=True)
class AssignMusicGroupStep:
    group: int
    music_id: str


@dataclass(frozen=True)
class SetMusicGroupLevelStep:
    group: int
    percent: int

    def __post_init__(self):
        if type(self.percent) is not int or not 0 <= self.percent <= 100:
            raise ValueError("Die Gruppenlautstärke muss zwischen 0 und 100 % liegen.")


@dataclass(frozen=True)
class SetMusicGroupCapacityStep:
    group: int
    capacity: int | None = None

    def __post_init__(self):
        if self.capacity is not None and (type(self.capacity) is not int or not 1 <= self.capacity <= GROUP_COUNT):
            raise ValueError("Die Musikgruppe erlaubt 1 bis 8 gleichzeitige Stücke.")


MUSIC_GROUP_STEP_TYPES = (AssignMusicGroupStep, SetMusicGroupLevelStep, SetMusicGroupCapacityStep)


def music_group_command(step, groups: tuple[MusicGroup, ...], resolve_midi) -> str:
    if type(step.group) is not int or step.group not in {group.slot for group in groups}:
        raise ValueError("Eine vorhandene Musikgruppe auswählen.")
    if isinstance(step, AssignMusicGroupStep):
        return f"imSetVolchan({resolve_midi(step.music_id)},{step.group});"
    if isinstance(step, SetMusicGroupLevelStep):
        return f"imSetChannelVolume({step.group},{(step.percent * 127 + 50) // 100});"
    if isinstance(step, SetMusicGroupCapacityStep):
        # The native maximum is eight players. A value at or above eight
        # bypasses the displacement rule when assigning a new player.
        limit = step.capacity if step.capacity is not None else GROUP_COUNT
        return f"imSetVolchanEntry({step.group},{limit});"
    raise TypeError("Unknown iMUSE group action.")
