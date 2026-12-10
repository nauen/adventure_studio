"""Emit ScummC speech declarations and native talk-message tags."""

import re

from .scumm_classic_voice import ClassicVoiceResource
from .scumm_speech_placement import SpeechPlacement, emit_positioned_speech


CLASSIC_VOICE_SLOT = "    // native voice declarations\n"


def install_classic_voice_declarations(source: str, room: str, plan) -> str:
    """Insert after room parameters, before any of the owned scripts."""
    rows = [entry.resource.declaration() for entry in plan if entry.room == room]
    if not rows:
        return source
    if source.count(CLASSIC_VOICE_SLOT) != 1:
        raise ValueError(f"{room}: Native Sprachressourcen brauchen eine eigene Deklarationsstelle.")
    return source.replace(CLASSIC_VOICE_SLOT, CLASSIC_VOICE_SLOT +
                          "".join(f"    {row}\n" for row in rows), 1)


def emit_classic_voice_line(resource: ClassicVoiceResource, actor: str | None,
                            encoded_subtitle: str, indent: str, placement: SpeechPlacement | None = None) -> str:
    """Keep compiler-owned tags separate from an already encoded author subtitle."""
    if actor is not None and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", actor):
        raise ValueError("Für native Sprache bitte einen vorhandenen Actor wählen.")
    text = f'"{resource.tag()}" {encoded_subtitle}'
    if placement is not None:
        return emit_positioned_speech(placement, actor, text, indent)
    call = f"actorSay({actor},{text})" if actor is not None else f"egoSay({text})"
    return f"{indent}{call};\n{indent}waitForMessage();\n"
