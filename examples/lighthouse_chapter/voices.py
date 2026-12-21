"""Install the bundled German performances into the ordinary Studio resources."""
from dataclasses import replace
from gzip import decompress
from pathlib import Path
import json

from adventure_studio.scumm_project import VoiceLineStep, canonical_json, parse_document
from adventure_studio.studio_raw_pcm_sound import apply_raw_room_sound, preview_raw_room_sound
from adventure_studio.studio_sequences import (
    dialogue_voice_lines, edit_dialogue_voice, set_default_voice_language,
)
from .score import RATE


def speech_manifest(raw):
    for label, identity in dialogue_voice_lines(raw):
        room, _, line = label.split(" / ", 2)
        yield room, identity, "Fenna", line
    for number, sequence in enumerate(parse_document(raw).interaction_sequences):
        for index, step in enumerate(sequence.steps):
            if (isinstance(step, VoiceLineStep) and not step.thought
                    and (not step.sound_id or step.sound_id.startswith("Stimme"))):
                yield (sequence.room, (number,index),
                       "Fenna" if step.actor_id == "SpeakerHarborMaster" else "Mara", step.text)


def author_voices(raw):
    manifest = tuple(speech_manifest(raw))
    source = json.loads(decompress(Path(__file__).with_name("stimmen.json.gz").read_bytes()))
    raw = set_default_voice_language(raw, "de")
    imported, steps = {}, {}
    for room, identity, speaker, text in manifest:
        if (room, speaker, text) not in imported:
            entry = source[speaker][text]
            pcm = bytes.fromhex(entry)
            sound = f"Stimme{len(imported)+1}"
            raw = apply_raw_room_sound(raw, room, sound, pcm, RATE,
                                       preview_raw_room_sound(raw,room,sound,pcm,RATE))
            imported[room,speaker,text] = sound
        sound = imported[room,speaker,text]
        if isinstance(identity, str):
            raw = edit_dialogue_voice(raw, identity, "de", sound)
        else:
            steps[identity] = sound
    document = parse_document(raw)
    sequences = tuple(replace(sequence, steps=tuple(
        replace(step, sound_id=steps[key], native_mouth_ticks=()) if
        (key := (number,index)) in steps else step
        for index, step in enumerate(sequence.steps)))
        for number, sequence in enumerate(document.interaction_sequences))
    return canonical_json(replace(document, interaction_sequences=sequences))
