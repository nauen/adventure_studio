"""Room transition configuration accepted by the stock SCUMM v6 engine."""

# ScummVM v2.8 script_v6.cpp (SO_ROOM_FADE), room.cpp (startScene),
# gfx.cpp (fadeIn/fadeOut). Scrolling modes are only implemented for fadeIn.
_OUTGOING = frozenset((0, 1, 2, 3, 4, 5, 6, 128, 129, 134, 135))
_INCOMING = _OUTGOING | {130, 131, 132, 133}


def room_transition_argument(incoming: int, outgoing: int) -> int:
    """Encode the entry and exit effect pair for ScummC screenEffect."""
    if type(incoming) is not int or incoming not in _INCOMING:
        raise ValueError("Unbekannter v6-Effekt für das Einblenden.")
    if type(outgoing) is not int or outgoing not in _OUTGOING:
        raise ValueError("Unbekannter v6-Effekt für das Ausblenden.")
    if outgoing == 2:
        raise ValueError("Ausblenden 2 bricht im getesteten v6-Laufzeitprofil ab. Wähle z. B. 135 für eine Spaltenblende.")
    value = outgoing << 8 | incoming
    if not value:
        raise ValueError("screenEffect(0) blendet sofort ein und setzt keinen neuen Übergang.")
    return value

# The directional labels follow scrollEffect(133 - code), not viewport coordinates.
_NAMES = {
    0: "Kein Übergangseffekt", 1: "Irisblende", 2: "Wischen von oben links",
    3: "Wischen von unten rechts", 4: "Umgekehrte Blockblende",
    5: "Umgekehrte Irisblende", 6: "Horizontales Wischen",
    128: "Pixelblende (Standard)", 129: "Sofort", 130: "Nach rechts schieben",
    131: "Nach links schieben", 132: "Nach unten schieben", 133: "Nach oben schieben",
    134: "Pixel für Pixel", 135: "Spaltenweise auflösen",
}


def room_transition_choices(*, incoming: bool) -> tuple[tuple[str, int], ...]:
    """Labels for the effect side; configuration still validates the pair."""
    return tuple((label, code) for code, label in _NAMES.items()
                 if code in (_INCOMING if incoming else _OUTGOING - {2}))
