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
    value = outgoing << 8 | incoming
    if not value:
        raise ValueError("screenEffect(0) blendet sofort ein und setzt keinen neuen Übergang.")
    return value
