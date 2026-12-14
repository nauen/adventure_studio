"""Native aggregate iMUSE music level, independent of player mixer volume."""
from dataclasses import dataclass

MASTER_MUSIC_LEVEL_SET = "Musik-Gesamtpegel setzen"
MASTER_MUSIC_LEVEL_READ = "Musik-Gesamtpegel als Spielwert speichern"


@dataclass(frozen=True)
class SetMasterMusicLevelStep:
    value: int | str

    def __post_init__(self):
        if type(self.value) is int and 0 <= self.value <= 127:
            return
        if isinstance(self.value, str) and self.value:
            # Document validation checks its existing typed game-value reference.
            return
        raise ValueError("Der Musik-Gesamtpegel benötigt 0 bis 127 oder einen vorhandenen Spielwert.")


@dataclass(frozen=True)
class ReadMasterMusicLevelStep:
    name: str

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("Für den Musik-Gesamtpegel einen Ziel-Spielwert wählen.")


def master_music_commands(step, game_value_expression):
    """The getter queues its result, so flush before reading VAR_SOUNDRESULT."""
    if isinstance(step, ReadMasterMusicLevelStep):
        target = game_value_expression(step.name)
        return ("imGetMasterVolume();", "soundKludge([-1]);", f"{target} = VAR_SOUNDRESULT;")
    if type(step.value) is int:
        return (f"imSetMasterVolume({step.value});", "soundKludge([-1]);")
    value = game_value_expression(step.value)
    return (f"if ({value} >= 0 && {value} <= 127) {{",
            f"    imSetMasterVolume({value});", "    soundKludge([-1]);", "}")
