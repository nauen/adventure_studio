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


def edit_voice_native_marks(raw: str, identity: str, step_number, enabled: bool,
                            text: str | None, language: str | None = None) -> str:
    """Edit only one explicitly chosen voice recording within the selected action."""
    from dataclasses import replace
    from math import isfinite

    from .scumm_project import VoiceLineStep, canonical_json, parse_document
    from .studio_sequences import _identity

    if type(enabled) is not bool:
        raise ValueError("Native Sprachwiedergabe ausdrücklich ein- oder ausschalten.")
    if (type(step_number) not in (int,float) or not isfinite(step_number)
            or int(step_number) != step_number):
        raise ValueError("Bitte eine gesprochene Zeile auswählen.")
    document = parse_document(raw)
    sequences = list(document.interaction_sequences)
    index = next((i for i,item in enumerate(sequences) if _identity(item)==identity), None)
    if index is None or not 0 <= int(step_number) < len(sequences[index].steps):
        raise ValueError("Bitte eine gesprochene Zeile auswählen.")
    sequence = sequences[index]
    items = list(sequence.steps)
    step = items[int(step_number)]
    if not isinstance(step, VoiceLineStep) or step.thought:
        raise ValueError("Der gewählte Schritt ist keine gesprochene Zeile.")
    marks = parse_voice_marks(text) if enabled else None
    if language is None:
        if enabled and step.sound_id is None:
            raise ValueError("Native Sprachzeilen benötigen eine VOC-Ressource.")
        edited = replace(step,native_mouth_ticks=marks)
    else:
        if not any(item.language==language for item in step.variants):
            raise ValueError("Bitte eine vorhandene Sprachvariante wählen.")
        edited = replace(step,variants=tuple(replace(item,native_mouth_ticks=marks)
                                             if item.language==language else item
                                             for item in step.variants))
    items[int(step_number)] = edited
    sequences[index] = replace(sequence,steps=tuple(items))
    return canonical_json(replace(document, interaction_sequences=tuple(sequences)))
