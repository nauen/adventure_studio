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
    return (f"    local script {symbol}() {{\n"
            "        int ASZonePrevious;\n"
            "        int ASZoneNow;\n"
            "        breakScript();\n"
            f"        ASZonePrevious = {test};\n"
            "        while (1) {\n"
            "            breakScript();\n"
            f"            ASZoneNow = {test};\n"
            "            if (ASZoneNow != ASZonePrevious) {\n"
            "                ASZonePrevious = ASZoneNow;\n"
            f"                if ({condition}) {{\n"
            f"{cue_start}"
            "                }\n"
            "            }\n"
            "        }\n"
            "    }\n")
