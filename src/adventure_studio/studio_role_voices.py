"""Record a whole speaker role through existing Studio VOC and voice bindings."""
from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import mkdtemp
import os
import subprocess
import wave

from .scumm_assets import native_feedback_lines, talk_opening_line_id
from .scumm_project import (DialogueVoiceCue, SoundAsset, VoiceLineStep,
                            canonical_json, parse_document)
from .scumm_raw_pcm_voc import encode_raw_pcm

RATE = 11025


@dataclass(frozen=True)
class VoiceTarget:
    id: str
    role: str
    room: str
    text: str
    sound_id: str | None
    sequence: int | None = None
    step: int | None = None


def voice_targets(raw, include_feedback=False):
    """Stable line identities plus the actual speakers of the native dialogue."""
    document = parse_document(raw)
    cues = {cue.line_id: cue for cue in document.dialogue_voice_cues}
    result = []
    for room in document.rooms:
        if include_feedback:
            for key, text in native_feedback_lines(room):
                result.append(VoiceTarget(key, "Ego", room.name, text,
                                          cues[key].sound_id if key in cues else None))
        for hotspot in room.hotspots:
            actor=next((a.id for a in document.actors if a.room==room.name and a.talk_hotspot==hotspot.id),None)
            for index,text in enumerate(hotspot.talk_lines):
                key=f"room.{room.name.lower()}.object.{hotspot.id.lower()}.talk.{index}"
                role=(hotspot.talk_actor_lines[index] if hotspot.talk_actor_lines else
                      actor or f"NPC:{room.name}:{hotspot.id}")
                result.append(VoiceTarget(key,role,room.name,text,cues[key].sound_id if key in cues else None))
        for index, rule in enumerate(room.talk_rules):
            default_actor = next((a.id for a in document.actors
                                  if a.room == room.name and a.talk_hotspot == rule.speaker_id), None)
            role = default_actor or f"NPC:{room.name}:{rule.speaker_id}"
            actor_by_line = dict(rule.actor_lines)

            def add(key, text):
                result.append(VoiceTarget(key, actor_by_line.get(key, role), room.name, text,
                                          cues[key].sound_id if key in cues else None))

            for stage_index, stage in enumerate((rule, *rule.stages)):
                prefix = f"room.{room.name.lower()}.dialogue.{index}"
                if stage_index:
                    prefix += f".stage.{stage_index - 1}"
                for line_index, text in enumerate(stage.opening_lines):
                    add(talk_opening_line_id(room.name, rule.speaker_id, prefix, line_index,
                                             stage_index == 0 and rule.legacy_opening_keys), text)
                for choice_index, choice in enumerate(stage.choices):
                    key=f"{prefix}.choice.{choice_index}.caption"
                    result.append(VoiceTarget(key,"Ego",room.name,choice.caption,cues[key].sound_id if key in cues else None))
                    for line_index, text in enumerate(choice.reply_lines):
                        add(f"{prefix}.choice.{choice_index}.reply.{line_index}", text)
    for seq_index, seq in enumerate(document.interaction_sequences):
        # Story-derived sequences are regenerated on sync. Only ordinary
        # authored native steps have persistent voice bindings.
        if seq.story_generated:
            continue
        for step_index, step in enumerate(seq.steps):
            if isinstance(step, VoiceLineStep) and not step.thought:
                result.append(VoiceTarget(f"sequence:{seq_index}:{step_index}",
                                          step.actor_id or "Ego", seq.room, step.text,
                                          step.sound_id, seq_index, step_index))
    return tuple(result)


def role_choices(raw, include_feedback=False):
    if not raw:
        return ()
    doc = parse_document(raw)
    labels = {a.id: a.display_name or a.id for a in doc.actors}
    labels["Ego"] = "Spielfigur"
    roles = dict.fromkeys(t.role for t in voice_targets(raw, include_feedback))
    return tuple((f"{labels.get(role, role)} ({role})" if role in labels else role, role)
                 for role in roles)


def role_plan(raw, role, replace_existing=False, include_feedback=False):
    if not raw or not role:
        return []
    return [[t.id, t.room, t.text, t.text] for t in voice_targets(raw, include_feedback)
            if t.role == role and (replace_existing or not t.sound_id)]


def available_models():
    """Only locally configured, existing model files; no service gets the text."""
    folder = os.environ.get("ADVENTURE_STUDIO_PIPER_MODELS")
    if not folder:
        return ()
    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        return ()
    return tuple(sorted(p.name for p in root.glob("*.onnx")
                        if p.is_file() and p.resolve().parent == root
                        and Path(str(p) + ".json").is_file()
                        and Path(str(p) + ".json").resolve().parent == root))


def local_piper(model):
    """Return a local voice prepared once for every line of the role."""
    if model not in available_models():
        raise ValueError("Bitte ein lokal installiertes Piper-Modell auswählen.")
    root = Path(os.environ["ADVENTURE_STUDIO_PIPER_MODELS"]).expanduser().resolve()
    try:
        # Keep the optional synthesizer out of the deterministic exporter.
        import onnxruntime
        from piper_tts import PiperVoice, SynthesisConfig
        onnxruntime.disable_telemetry_events()
    except ImportError as exc:
        raise ValueError("Piper fehlt. Installiere piper-tts und FFmpeg für die lokale Vertonung.") from exc
    voice = PiperVoice.load(root / model)
    config = SynthesisConfig(length_scale=1.0, noise_scale=.45, noise_w_scale=.55)

    def synthesize(text):
        output = BytesIO()
        with wave.open(output, "wb") as file:
            voice.synthesize_wav(text, file, syn_config=config)
        try:
            result = subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "wav", "-i", "pipe:0", "-ac", "1",
                 "-ar", str(RATE), "-af", "highpass=f=75,volume=1.28", "-f", "u8", "pipe:1"],
                input=output.getvalue(), check=True, capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError(f"Lokale Sprachaufnahme konnte nicht in VOC-PCM umgewandelt werden: {exc}") from exc
        return result.stdout
    return synthesize


@dataclass(frozen=True)
class RoleVoicePreview:
    project_hash: str
    role: str
    replace_existing: bool
    rows: tuple[tuple[str, ...], ...]
    native_project: str
    recordings: tuple[bytes, ...]
    include_feedback: bool = False


def _digest(raw):
    return sha256(raw.encode("utf-8")).hexdigest()


def prepare_role_voice(raw, role, replace_existing, rows, synthesize, include_feedback=False):
    """Preview all selected role lines atomically; do not touch current project."""
    expected = role_plan(raw, role, replace_existing, include_feedback)
    if not isinstance(rows, (list, tuple)):
        raise ValueError("Bitte zuerst die Rollenliste laden.")
    rows = tuple(tuple(row) for row in rows)
    # The author may correct pronunciation, not silently change the line identity
    # or subtitle. A stale selection or other edited cell is a visible error.
    actual_identities = [list(r[:3]) for r in rows]
    expected_identities = [r[:3] for r in expected]
    if not expected or actual_identities != expected_identities:
        mismatch = next((i + 1 for i, (actual, wanted) in enumerate(zip(actual_identities, expected_identities))
                         if actual != wanted), None)
        detail = f"{len(rows)} geladen, {len(expected)} erwartet; Rolle {role}, vorhandene ersetzen: {replace_existing}"
        if mismatch is not None:
            detail += f"; erstes abweichendes Zeilenmerkmal in Zeile {mismatch}"
        raise ValueError(f"Bitte die aktuelle Rollenliste laden; nur Sprechtexte bearbeiten. ({detail})")
    if any(len(row) != 4 or not isinstance(row[3], str) or not row[3].strip() for row in rows):
        raise ValueError("Jede Zeile braucht einen Sprechtext.")
    doc = parse_document(raw)
    targets = {t.id: t for t in voice_targets(raw, include_feedback)}
    existing = {s.id: s for s in doc.sound_assets}
    reserved = set(existing) | {a.id for a in (*doc.music_assets, *doc.device_sound_assets)}
    cues = {c.line_id: c for c in doc.dialogue_voice_cues}
    steps = {}
    synthesized = {}
    heard = []
    for key, _, _, spoken in rows:
        t = targets[key]
        if spoken not in synthesized:
            pcm = synthesize(spoken)
            if not isinstance(pcm, bytes) or not pcm or max(pcm) - min(pcm) < 35:
                raise ValueError(f"Keine hörbare Sprachaufnahme: {t.text}")
            synthesized[spoken] = pcm
        pcm = synthesized[spoken]
        heard.append(pcm)
        voc = encode_raw_pcm(pcm, RATE).data
        digest = sha256(t.room.encode("utf-8") + b"\0" + voc).hexdigest()[:16]
        id_base = "Speech" + digest
        sound_id = id_base
        suffix = 1
        while sound_id in reserved and (sound_id not in existing or
                  existing[sound_id] != SoundAsset(sound_id, t.room, voc)):
            sound_id = f"{id_base}_{suffix}"
            suffix += 1
        if sound_id not in reserved:
            existing[sound_id] = SoundAsset(sound_id, t.room, voc)
            reserved.add(sound_id)
        if t.sequence is not None:
            steps[t.sequence, t.step] = sound_id
        else:
            previous = cues.get(key)
            cues[key] = DialogueVoiceCue(key, t.text, sound_id, previous.variants if previous else ())
    sequences = tuple(replace(seq, steps=tuple(
        replace(step, sound_id=steps[i,j], native_mouth_ticks=()) if (i,j) in steps else step
        for j, step in enumerate(seq.steps))) if any(a == i for a, _ in steps) else seq
        for i, seq in enumerate(doc.interaction_sequences))
    candidate = canonical_json(replace(doc, sound_assets=tuple(existing.values()),
                                      dialogue_voice_cues=tuple(cues[k] for k in sorted(cues)),
                                      interaction_sequences=sequences))
    parse_document(candidate)
    return RoleVoicePreview(_digest(raw), role, replace_existing, rows, candidate, tuple(heard), include_feedback)


def apply_role_voice(raw, role, replace_existing, rows, checked, include_feedback=False):
    if (checked is None or include_feedback != checked.include_feedback or _digest(raw) != checked.project_hash or
            (role, replace_existing, tuple(tuple(r) for r in rows)) !=
            (checked.role, checked.replace_existing, checked.rows)):
        raise ValueError("Projekt, Rolle oder Sprechtexte wurden geändert. Bitte nochmals vorbereiten.")
    return checked.native_project


def write_voice_preview(checked):
    path = Path(mkdtemp(prefix="studio-role-voice-")) / "rolle.wav"
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(1)
        file.setframerate(RATE)
        file.writeframes((b"\x80" * (RATE // 3)).join(checked.recordings))
    return str(path)
