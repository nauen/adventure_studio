"""Plan several ordinary native staging actions before inserting them together."""
from dataclasses import dataclass, replace
from hashlib import sha256
from .scumm_project import parse_document
from .studio_sequences import _identity, _checked, _build_step, _describe, room_sound_ids
from .scumm_frame_wait import FRAME_WAIT_KIND
from .studio_screen_overlay import SCREEN_OVERLAY_KIND, ScreenOverlayStep, import_fullscreen_overlay, overlay_indices

KINDS = ("Sound stoppen", "Sound starten", "Actor drehen", "Actor animieren",
         "Gesprochene Zeile", SCREEN_OVERLAY_KIND, FRAME_WAIT_KIND, "Warten")
EGO_SPEAKER = "__ego_speech__"

@dataclass(frozen=True)
class SceneBlock:
    selection: str
    steps: tuple
    position: int
    source: str
    candidate: str

def selected_scene(raw, selection):
    if not raw or not selection:
        raise ValueError("Bitte eine bearbeitbare Interaktion wählen.")
    doc = parse_document(raw)
    for scene in doc.interaction_sequences:
        if not scene.story_generated and _identity(scene) == selection:
            return doc, scene
    raise ValueError("Bitte eine bearbeitbare Interaktion wählen.")

def scene_resources(raw, selection, actor_id=None):
    doc, scene = selected_scene(raw, selection)
    actors = [a for a in doc.actors if a.room == scene.room]
    actor = next((a for a in actors if a.id == actor_id), None)
    costume = next((c for c in doc.costumes if actor and c.name == actor.costume), None)
    return [a.id for a in actors], [a.name for a in costume.animations if a.index is not None] if costume else [], list(room_sound_ids(raw, scene.room))

def build_staging_step(kind, actor, animation, sound, direction, frames, *,
                       subtitle=None, speech_placement=None, overlay_path=None, shot_room=None):
    if kind not in KINDS:
        raise ValueError("Bitte eine Regieaktion wählen.")
    if actor == EGO_SPEAKER:
        if kind.startswith("Actor"):
            raise ValueError("Für diese Regieaktion bitte einen Actor wählen.")
        actor = None
    if kind == "Gesprochene Zeile":
        if not isinstance(subtitle, str) or not subtitle.strip():
            raise ValueError("Bitte Sprechtext eingeben.")
        # New lines inherit the room's authored visible caption placement.
        # Role voice assignment stays with the existing normal voice editor.
        if speech_placement is not None:
            return _build_step(kind, actor, None, None, None, speech_placement.x,
                               speech_placement.y, speech_placement.alignment, subtitle,
                               text_right=speech_placement.clip_right)
        return _build_step(kind, actor, None, None, None, None, None, None, subtitle)
    if kind == SCREEN_OVERLAY_KIND:
        return import_fullscreen_overlay(overlay_path,frames,room=shot_room)
    return _build_step(kind, actor, animation, sound, frames, None, None, direction)

def prepare_scene_block(raw, selection, position, steps):
    doc, scene = selected_scene(raw, selection)
    if type(position) not in (int, float) or int(position) != position or not 0 <= position <= len(scene.steps):
        raise ValueError("Bitte eine Einfügeposition wählen.")
    if not steps:
        raise ValueError("Bitte mindestens einen Regieschritt vorbereiten.")
    position = int(position)
    updated = replace(scene, steps=scene.steps[:position] + tuple(steps) + scene.steps[position:])
    candidate = _checked(replace(doc, interaction_sequences=tuple(updated if s is scene else s for s in doc.interaction_sequences)))
    return SceneBlock(selection, tuple(steps), position, sha256(raw.encode()).hexdigest(), candidate)

def adopt_scene_block(raw, selection, position, steps, ticket):
    if ticket is None or ticket != prepare_scene_block(raw, selection, position, steps):
        raise ValueError("Der Regieentwurf oder das Projekt wurde geändert. Bitte erneut prüfen.")
    return ticket.candidate

def scene_block_shot_preview(raw, selection, steps):
    """Show the actual opaque 320x200 shot using the current room palette."""
    from PIL import Image
    doc,scene=selected_scene(raw,selection)
    shot=next((step for step in reversed(steps) if isinstance(step,ScreenOverlayStep)),None)
    if shot is None:
        return None
    room=next(r for r in doc.rooms if r.name==scene.room)
    pixels=overlay_indices(shot,room.palette,room.palette_cycles)
    visual=Image.frombytes("P",(shot.width,shot.height),pixels)
    visual.putpalette(bytes(c for rgb in room.palette for c in rgb))
    return visual.convert("RGB")


def describe_block(steps):
    return "\n".join(f"{i+1}. {_describe(step)}" for i, step in enumerate(steps))
