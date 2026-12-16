"""The native start condition for entering or leaving an assigned walkbox."""
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class WalkZoneTrigger:
    edge: str
    box: int
    actor: str | None = None  # The currently controlled character when omitted.

    def __post_init__(self):
        if self.edge not in ("enter", "leave"):
            raise ValueError("Für die Laufzone Betreten oder Verlassen wählen.")
        if type(self.box) is not int or self.box < 1:
            raise ValueError("Bitte einen vorhandenen Laufbereich wählen.")
        if self.actor is not None and (not isinstance(self.actor, str)
                                       or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.actor) is None):
            raise ValueError("Bitte eine gültige Figur für die Laufzone wählen.")

    def inside(self):
        actor = self.actor or "VAR_EGO"
        return f"(getActorRoom({actor}) == VAR_ROOM && getActorWalkBox({actor}) == {self.box})"


def emit_zone_watcher(symbol: str, trigger: WalkZoneTrigger, cue_start: str) -> str:
    """One local cooperative slot; the first sample initializes, not fires."""
    test = trigger.inside()
    condition = "ASZoneNow" if trigger.edge == "enter" else "!ASZoneNow"
    tracks_player = trigger.actor is None
    # Switching control is not a movement: sample the new figure before
    # comparing subsequent position changes. A named figure needs no reset.
    player_var = "        int ASZoneActor;\n" if tracks_player else ""
    player_init = "        ASZoneActor = VAR_EGO;\n" if tracks_player else ""
    player_change = (
        "if (ASZoneActor != VAR_EGO) {\n"
        "                ASZoneActor = VAR_EGO;\n"
        "                ASZonePrevious = ASZoneNow;\n"
        "            } else "
    ) if tracks_player else ""
    return (f"    local script {symbol}() {{\n"
            "        int ASZonePrevious;\n"
            "        int ASZoneNow;\n"
            f"{player_var}"
            "        breakScript();\n"
            f"{player_init}"
            f"        ASZonePrevious = {test};\n"
            "        while (1) {\n"
            "            breakScript();\n"
            f"            ASZoneNow = {test};\n"
            f"            {player_change}if (ASZoneNow != ASZonePrevious) {{\n"
            "                ASZonePrevious = ASZoneNow;\n"
            f"                if ({condition}) {{\n"
            f"{cue_start}"
            "                }\n"
            "            }\n"
            "        }\n"
            "    }\n")
