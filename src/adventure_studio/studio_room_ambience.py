"""One reviewed room-audio assignment using the existing native cue model."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import wave
import re

from .scumm_project import (parse_document, canonical_json, RoomCue, SoundAsset, SoundEffectStep,
                            VoiceLineStep, SetGameVariableStep, game_variable_names)
from .scumm_cue_condition import BranchCue, walk_cue_actions
from .scumm_frame_wait import WaitScriptUpdates
from .scumm_room_palette_actions import RoomColor
from .studio_sequences import _checked


@dataclass(frozen=True)
class AmbienceReview:
    project: str
    descriptions: tuple[str, ...]
    audio: bytes
    ticket: tuple


def _voice_ids(doc):
    ids={c.sound_id for c in doc.dialogue_voice_cues}
    ids.update(step.sound_id for seq in doc.interaction_sequences
               for step in walk_cue_actions(seq.steps) if isinstance(step, VoiceLineStep) and step.sound_id)
    return ids


def ambience_sources(raw):
    doc=parse_document(raw)
    voices=_voice_ids(doc)
    return [(f"{a.room}: {a.id}",f"{a.room}|{a.id}") for a in doc.sound_assets if a.id not in voices]


def _color_profile(doc, room):
    return next((c for c in doc.room_cues if c.room==room and c.start_on_entry
                 and not c.repeat_until_stopped and c.steps and not c.on_cancel
                 and all(isinstance(s,RoomColor) and 0<=s.index<16 for s in c.steps)),None)


def _preview_wav(voc):
    """Preview the existing uncompressed 8-bit mono VOC; never resample it."""
    if len(voc)<33 or not voc.startswith(b"Creative Voice File\x1a") or voc[26]!=1 or voc[31]!=0:
        raise ValueError("Für die Vorschau ist ein unkomprimierter 8-Bit-Mono-VOC-Ton nötig.")
    length=int.from_bytes(voc[27:30],"little")
    if length<3 or len(voc)!=30+length+1 or voc[-1]!=0:
        raise ValueError("Für diese Vorschau wird ein einzelner unveränderter PCM-Block benötigt.")
    rate=round(1_000_000/(256-voc[30]))
    file=BytesIO()
    with wave.open(file,"wb") as w:
        w.setnchannels(1);w.setsampwidth(1);w.setframerate(rate);w.writeframes(voc[32:-1])
    return file.getvalue()


def prepare_room_ambience(raw, source, targets, suffix, title, copy_colors, *, pause_during_scene=False):
    doc=parse_document(raw)
    if source not in {i for _,i in ambience_sources(raw)}:
        raise ValueError("Bitte einen vorhandenen Ton für die Raumkulisse wählen.")
    source_room,source_id=source.split("|",1)
    sound=next(a for a in doc.sound_assets if a.room==source_room and a.id==source_id)
    audio=_preview_wav(sound.voc)
    targets=tuple(targets or ())
    if not targets or len(set(targets))!=len(targets) or not set(targets)<={r.name for r in doc.rooms}:
        raise ValueError("Bitte mindestens einen vorhandenen Zielraum wählen.")
    if not isinstance(suffix,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",suffix):
        raise ValueError("Bitte eine gültige ASCII-Endung für die Sound-ID eingeben.")
    if not isinstance(title,str) or not title.strip():
        raise ValueError("Bitte den Hintergrundablauf benennen.")
    title=title.strip()
    profile=_color_profile(doc,source_room) if copy_colors else None
    if copy_colors and profile is None:
        raise ValueError("Der Quellraum besitzt keine reine Bedienleisten-Farbvorlage.")
    if type(pause_during_scene) is not bool:
        raise ValueError("Bitte die Szenenpause eindeutig wählen.")
    sounds=list(doc.sound_assets);cues=list(doc.room_cues);descriptions=[]
    used_values=set(game_variable_names(doc))
    for target in targets:
        sid=target+suffix
        existing=next((asset for asset in sounds if asset.id==sid),None)
        reuse=existing is not None and (target,sid)==(source_room,source_id) and existing==sound
        if existing is not None and not reuse:
            raise ValueError(f"{target}: Sound {sid} ist bereits belegt.")
        if any(c.room==target and c.label.casefold() in (title.casefold(),(title+" beim Verlassen aus").casefold()) for c in cues):
            raise ValueError(f"{target}: Ein gleich benannter Ablauf besteht bereits.")
        ids={c.id for c in cues if c.room==target or c.scope=="game"}
        def next_id():
            i=1
            while f"Cue{i}" in ids: i+=1
            new=f"Cue{i}";ids.add(new);return new
        if profile:
            if _color_profile(doc,target):
                raise ValueError(f"{target}: Eine Bedienleisten-Farbvorlage ist bereits vorhanden.")
            cues.append(RoomCue(target,next_id(),profile.label,profile.steps,start_on_entry=True))
        if not reuse:
            sounds.append(SoundAsset(sid,target,sound.voc))
        play=BranchCue("sound-active:"+sid,"==",0,(SoundEffectStep(sid,"start"),),())
        if pause_during_scene:
            # Native scene-boundary hooks run after both normal closure and
            # Escape. A global hook only sets a game value; the room-local
            # repeating cue owns its own audio and therefore its cleanup.
            # Do not stop or start arbitrary room scripts from a skippable
            # action, and do not rely on a one-off stop of a repeated sound.
            token=sha256((target+"|"+sid).encode()).hexdigest()[:10]
            variable="AmbPause"+token
            n=1
            while variable in used_values:
                variable=f"AmbPause{token}_{n}";n+=1
            used_values.add(variable)
            def global_id(prefix):
                all_ids={c.id for c in cues}|ids
                identity=prefix+token;i=1
                while identity in all_ids:
                    identity=f"{prefix}{token}_{i}";i+=1
                ids.add(identity)
                return identity
            for phase,amount,label in (("start",1,title+" bei Szenenbeginn pausieren"),
                                       ("end",0,title+" nach Szenenende fortsetzen")):
                if any(c.room==target and c.label.casefold()==label.casefold() for c in cues):
                    raise ValueError(f"{target}: Ein gleich benannter Ablauf besteht bereits.")
                cues.append(RoomCue(target,global_id("AmbScene"+phase.title()),label,
                    (SetGameVariableStep(variable,amount),),scope="game",
                    scene_boundary_trigger=phase,continue_during_scene=True))
            play=BranchCue(variable,"==",0,(play,),(
                BranchCue("sound-active:"+sid,"!=",0,(SoundEffectStep(sid,"stop"),),()),))
        cues.append(RoomCue(target,next_id(),title,(play,WaitScriptUpdates(2)),
            start_on_entry=True,continue_during_scene=True,repeat_until_stopped=True))
        cues.append(RoomCue(target,next_id(),title+" beim Verlassen aus",(SoundEffectStep(sid,"stop"),),start_on_exit=True))
        descriptions.append(f"{target}: {sid} startet beim Betreten, wiederholt ohne Überlagerung und stoppt beim Verlassen."
                            +(" Bedienleistenfarben aus der Vorlage übernommen." if profile else "")
                            +(" Pausiert in Zwischenszenen und wird nach Normal oder Escape fortgesetzt." if pause_during_scene else ""))
    candidate=_checked(replace(doc,sound_assets=tuple(sounds),room_cues=tuple(cues)))
    return AmbienceReview(candidate,tuple(descriptions),audio,
                         (sha256(raw.encode()).hexdigest(),source,targets,suffix,title,copy_colors,pause_during_scene))


def adopt_room_ambience(raw,source,targets,suffix,title,copy_colors,ticket,*,pause_during_scene=False):
    plan=prepare_room_ambience(raw,source,targets,suffix,title,copy_colors,pause_during_scene=pause_during_scene)
    if plan.ticket!=ticket:
        raise ValueError("Bitte aktuelle Raumkulisse erneut prüfen.")
    return plan.project
