"""Plan v6 voice declarations and verify the actual SOU emitted by ScummC."""

from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from struct import iter_unpack, unpack_from

from .scumm_classic_voice import ClassicVoiceResource


_SOU_HEADER = b"SOU \0\0\0\0"


@dataclass(frozen=True)
class ClassicClip:
    room: str
    sound_id: str
    ticks: tuple[int, ...]
    voc: bytes


@dataclass(frozen=True)
class PlannedClassicVoice:
    room: str
    sound_id: str
    resource: ClassicVoiceResource
    voc: bytes


@dataclass(frozen=True)
class LinkedClassicVoice:
    symbol: str
    offset: int  # VCTL header offset; ScummVM skips its 8-byte header
    control_size: int
    audio_sha256: str


def plan_classic_voice(clips, reserved_symbols=()) -> tuple[PlannedClassicVoice, ...]:
    """One declaration for each room, source voice and authored set of sync ticks."""
    reserved = {symbol.casefold() for symbol in reserved_symbols}
    audio = {}
    canonical = {}
    for clip in clips:
        if not isinstance(clip, ClassicClip) or not clip.room:
            raise ValueError("Für die native Sprachzeile fehlt der Raum.")
        if not isinstance(clip.voc, bytes) or len(clip.voc) < 27 or not clip.voc.startswith(b"Creative Voice File\x1a"):
            raise ValueError("Native Sprachzeilen benötigen eine VOC-Ressource.")
        filename = f"{clip.sound_id}.voc"
        ClassicVoiceResource("ASValidate", filename, clip.ticks)
        file_key = filename.casefold()
        if audio.setdefault(file_key, (filename, clip.voc)) != (filename, clip.voc):
            raise ValueError("Zwei unterschiedliche Sprachdateien verwenden denselben Exportnamen.")
        canonical[clip.room, clip.sound_id, clip.ticks] = clip.voc

    result = []
    candidate = 0
    for (room, sound_id, ticks), voc in sorted(canonical.items()):
        while True:
            symbol = f"ASNativeVoice{candidate}"
            candidate += 1
            if symbol.casefold() not in reserved:
                break
        reserved.add(symbol.casefold())
        resource = ClassicVoiceResource(symbol, f"{sound_id}.voc", ticks)
        result.append(PlannedClassicVoice(room, sound_id, resource, voc))
    return tuple(result)


def project_classic_voice_plan(document) -> tuple[PlannedClassicVoice, ...]:
    """Collect marked base or translated recordings from the typed project."""
    from .scumm_project import VoiceLineStep

    assets = {(item.room,item.id):item.voc for item in document.sound_assets}
    clips = []
    for sequence in document.interaction_sequences:
        for step in sequence.steps:
            if isinstance(step, VoiceLineStep):
                for voice in (step,*step.variants):
                    if voice.native_mouth_ticks is not None:
                        key = sequence.room,voice.sound_id
                        voc = assets.get(key)
                        if voc is None:
                            raise ValueError(f"{sequence.room}: Native Sprachzeilen benötigen eine VOC-Ressource.")
                        clips.append(ClassicClip(sequence.room, voice.sound_id, voice.native_mouth_ticks, voc))
    reserved = ({room.name for room in document.rooms} |
                {item.id for room in document.rooms for item in room.hotspots} |
                {item.id for item in (*document.actors,*document.sound_assets,*document.music_assets,
                                      *document.device_sound_assets)} |
                {item.name for item in document.costumes})
    return plan_classic_voice(clips,reserved)


def validate_classic_sou(data: bytes | None, expected) -> tuple[LinkedClassicVoice, ...]:
    """Reject missing, incomplete or stale staged voice output before publishing a game."""
    pending = defaultdict(list)
    for entry in expected:
        pending[entry.resource.marks].append(entry)
    if not pending:
        if data is not None:
            raise ValueError("Der Linker hat unerwartet eine native Sprachdatei erzeugt.")
        return ()
    if not isinstance(data, bytes) or not data.startswith(_SOU_HEADER):
        raise ValueError("Die erwartete verlinkte SOU-Sprachdatei fehlt oder ist ungültig.")
    pos = len(_SOU_HEADER)
    seen = []
    while pos < len(data):
        if len(data) < pos+8 or data[pos:pos+4] != b"VCTL":
            raise ValueError("Der native VCTL-Sprachkopf fehlt.")
        length, = unpack_from(">I",data,pos+4)
        after = pos+length
        if length < 8 or length % 2 or after > len(data):
            raise ValueError("Der native VCTL-Sprachkopf ist unvollständig.")
        ticks = tuple(t for (t,) in iter_unpack(">H", data[pos+8:after]))
        options = pending.get(ticks, [])
        # Use full original byte ranges and the next block boundary rather than
        # locating a magic string that could naturally occur in sampled audio.
        for index, entry in enumerate(options):
            end = after+len(entry.voc)
            if data.startswith(entry.voc, after) and (end == len(data) or data[end:end+4] == b"VCTL"):
                seen.append(LinkedClassicVoice(entry.resource.symbol, pos, length, sha256(entry.voc).hexdigest()))
                options.pop(index)
                pos = end
                break
        else:
            raise ValueError("Die verlinkte Sprachdatei enthält andere Mundmarken oder Audio-Bytes.")
    if any(pending.values()):
        raise ValueError("In der verlinkten Sprachdatei fehlt eine erwartete Zeile.")
    return tuple(seen)
