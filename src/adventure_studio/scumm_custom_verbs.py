"""Additional ordinary player verbs in the classic on-screen action strip."""
from dataclasses import dataclass
import re

from .scumm_room_notice import RoomNoticeStep, room_notice_literal
from .scumm_verb_presentation import verb_visibility_commands


# These shortcuts already select classic verbs or control the stock bootstrap.
CLASSIC_KEYS = frozenset(map(ord, "wgpuolctrq"))


@dataclass(frozen=True)
class CustomVerb:
    id: str
    label: str
    x: int
    y: int
    key: int | None = None

    def __post_init__(self):
        if not isinstance(self.id, str) or re.fullmatch(r"ASCustomVerb[0-9]+", self.id) is None:
            raise ValueError("Eigene Spielaktionen brauchen eine gültige ID.")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("Bitte einen Namen für die Spielaktion eingeben.")
        RoomNoticeStep(self.label, presentation="raster")
        # A regular v6 verb outside the dedicated strip can receive a click
        # without being rendered. Only expose locations in the visible strip.
        if (type(self.x) is not int or type(self.y) is not int
                or not 0 <= self.x < 320 or not 144 <= self.y < 200):
            raise ValueError("Bitte eine Position in der sichtbaren Aktionsleiste wählen (X 0–319, Y 144–199).")
        if self.key is not None and (type(self.key) is not int or not 0 <= self.key <= 255):
            raise ValueError("Bitte eine darstellbare Taste für die Spielaktion wählen.")
        if self.key in CLASSIC_KEYS:
            raise ValueError("Diese Taste wird bereits von der klassischen Bedienung verwendet.")


def validate_custom_verbs(verbs):
    if not isinstance(verbs, tuple) or any(not isinstance(verb, CustomVerb) for verb in verbs):
        raise ValueError("Eigene Spielaktionen müssen als geordnete Liste vorliegen.")
    if len({v.id for v in verbs}) != len(verbs) or len({v.label.casefold() for v in verbs}) != len(verbs):
        raise ValueError("Eigene Spielaktionen brauchen unterschiedliche Namen.")
    keys = [v.key for v in verbs if v.key]
    if len(set(keys)) != len(keys):
        raise ValueError("Zwei eigene Spielaktionen können nicht dieselbe Taste verwenden.")
    if len({(v.x, v.y) for v in verbs}) != len(verbs):
        raise ValueError("Wähle für jede eigene Spielaktion einen eigenen Startpunkt in der Leiste.")


def install_custom_verbs(source, header, verbs, *, byte_for=None, track_availability=False):
    if not verbs:
        return source, header
    start = "        setCurrentVerb(invUp);\n"
    end = "        undim(vrb);\n"
    route = "Close, TalkTo, Pull ])) {"
    if any(source.count(marker) != 1 for marker in (start, end, route)):
        raise ValueError("Unerwarteter Aufbau der nativen Aktionsleiste.")
    init, visibility, selection = [], [], []
    for verb in verbs:
        header += f"\nverb {verb.id};"
        init.extend((
            f"        setCurrentVerb({verb.id});",
            "        initVerb();",
            f"        setVerbName({room_notice_literal(verb.label, byte_for)});",
            f"        setVerbXY({verb.x},{verb.y});",
            "        setVerbColor(color);",
            "        setVerbHiColor(hiColor);",
            "        setVerbDimColor(dimColor);",
        ))
        if verb.key:
            init.append(f"        setVerbKey({verb.key});")
        modes = (verb_visibility_commands(verb.id, "show") if track_availability else
                 ("if(show) setVerbOn();", "else setVerbOff();"))
        visibility.extend((f"        setCurrentVerb({verb.id});",
                           *("        " + command for command in modes), "        redrawVerb();"))
        selection.append(f"cmd == {verb.id}")
    source = source.replace(start, "\n".join(init) + "\n\n" + start, 1)
    source = source.replace(end, end + "\n" + "\n".join(visibility) + "\n", 1)
    # Independent comparisons leave the native isAnyOf stack list unchanged.
    source = source.replace(route, "Close, TalkTo, Pull ]) || " + " || ".join(selection) + ") {", 1)
    return source, header + "\n"
