"""Use native v6 ticks in the authoring form without silently sorting markers."""

import re

from .scumm_classic_voice import check_voice_marks


def parse_voice_marks(text: str | None) -> tuple[int, ...]:
    """An empty field means native speech with no explicit mouth transitions."""
    if text is None:
        return ()
    if not isinstance(text, str):
        raise ValueError("Mundmarken als kommaseparierte Tickzahlen eingeben.")
    value = text.strip()
    if not value:
        return ()
    if not re.fullmatch(r"[0-9]+(?:[ \t]*,[ \t]*[0-9]+)*", value):
        raise ValueError("Mundmarken als kommaseparierte Tickzahlen eingeben.")
    ticks = tuple(int(part) for part in value.split(","))
    check_voice_marks(ticks)
    return ticks


def format_voice_marks(ticks: tuple[int, ...]) -> str:
    check_voice_marks(ticks)
    return ", ".join(str(tick) for tick in ticks)
