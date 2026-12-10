"""Stop the classic iMUSE bus without silencing the separate VOC mixer."""

from dataclasses import dataclass

STOP_ALL_MUSIC_KIND = "Alle Musikstücke stoppen"


@dataclass(frozen=True)
class StopAllMusicStep:
    def scummc(self) -> str:
        # The ScummC iMUSE command is queued. Flush it here so an authored
        # subsequent start/status action observes the completed stop.
        return "imStopAllSounds(); soundKludge([-1]);"
