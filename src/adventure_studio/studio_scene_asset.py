"""Story-driven room image request and verified linked asset identity.

A provider responds outside the build. The approved, fitted native pixels
are the actual resource; a source-file hash records the imported original.
"""
from dataclasses import replace
from hashlib import sha256
import json

from .image_pipeline import IndexedImage
from .scumm_project import parse_document
from .story import AssetRef
from .studio_object_asset import validate_object_asset
from .story_document import canonical_story_json, parse_story_document


def background_asset(story, room_id):
    return next((a for a in story.assets if (a.target_kind, a.target_id, a.asset_kind)
                 == ("scene", room_id, "background")), None)


def scene_image_request(story_raw, native_raw, room_id):
    """Describe the real selected scene and its actual Canvas, not a fixture."""
    story = parse_story_document(story_raw)
    scene = next((s for s in story.scenes if s.id == room_id), None)
    room = next((r for r in parse_document(native_raw).rooms if r.name == room_id), None)
    if scene is None or room is None:
        raise ValueError("Bitte einen Raum des verbundenen Story-Projekts wählen.")
    request = {
        "scene_id": scene.id, "title": scene.title, "description": scene.description,
        "width": room.geometry.room_width, "height": room.geometry.room_height,
        "normal_gameplay_viewport_width": room.geometry.viewport_width,
        "visible_stage_height": 144,  # ordinary classic v6 playfield, not a room-size limit
        "art_direction": ("Eigenständiges, detailliertes klassisches Point-and-Click-Pixel-Art-Raumbild. "
                          "Klar lesbare Rätselobjekte, echte Raumtiefe und freie begehbare Flächen. "
                          "Keine Figuren, Schrift oder Bedienleiste in die Kulisse malen. "
                          "Im normalen klassischen Spiel liegen notwendige Hinweise, Ausgänge und Laufwege "
                          "vollständig im Spielbereich y=0 bis 143; darunter liegt die Bedienleiste. "
                          "Bei breiten Räumen bleibt die Kulisse horizontal scrollbar."),
        "objects": [{"id": item.id, "name": item.name, "description": item.description,
                     "native_initial_anchor": [h.x,h.y] if (h:=next((h for h in room.hotspots if h.id==item.id),None)) else None}
                    for item in story.items if item.scene_id == room_id],
        "puzzles": [{"id": puzzle.id, "target": puzzle.target_label or puzzle.title,
                     "description": puzzle.target_description or "",
                     "destination": puzzle.opens_scene_id}
                    for puzzle in story.puzzles if puzzle.scene_id == room_id],
    }
    return json.dumps(request, ensure_ascii=False, indent=2)


def room_image_digest(room):
    if not room.authored_background:
        raise ValueError(f"{room.name}: Keine freigegebene eigene Raumgrafik vorhanden.")
    # Unused appended palette slots may be added when a new inventory
    # item or room is authored. The indexed image owns only the prefix
    # needed by its actual pixels; its indices and used RGBs remain stable.
    return IndexedImage(room.pixels, room.palette[:max(room.pixels)+1],
                        room.geometry.room_width, room.geometry.room_height, "native-room-background").digest


def story_without_bound_scene_assets(story):
    """Generate the Story layout; a linked caller must validate all references."""
    if any((a.target_kind,a.asset_kind) not in {("scene","background"), ("item","object_sprite"),
                                               ("puzzle","object_states")} for a in story.assets):
        raise ValueError("SCUMM exporter does not yet support versioned asset references for this resource type")
    return replace(story,assets=()) if story.assets else story


def validate_scene_assets(story, rooms):
    """Fail closed for missing, incorrectly assigned or altered approved images."""
    story_without_bound_scene_assets(story)
    names = {r.name:r for r in rooms}
    for ref in story.assets:
        if ref.target_kind != "scene":
            validate_object_asset(story, rooms, ref)
            continue
        room = names.get(ref.target_id)
        if room is None or not room.authored_background or room_image_digest(room) != ref.digest:
            raise ValueError(f"{ref.target_id}: Die freigegebene Raumgrafik fehlt oder wurde geändert. "
                             "Im Bildauftrag die Freigabe prüfen oder ausdrücklich aufheben.")
    return story


def bind_scene_image(story_raw, painted_raw, room_id, source, source_id):
    """Bind the already reviewed image, without duplicating native pixels."""
    if not isinstance(source, bytes) or not source or not isinstance(source_id,str) or not source_id.strip():
        raise ValueError("Bitte Original-PNG und Herkunft angeben.")
    story = parse_story_document(story_raw)
    scene = next((s for s in story.scenes if s.id==room_id),None)
    document = parse_document(painted_raw)
    room = next((r for r in document.rooms if r.name==room_id),None)
    if scene is None or room is None:
        raise ValueError("Bitte einen Raum des verbundenen Story-Projekts wählen.")
    if background_asset(story, room_id):
        raise ValueError("Bitte die vorhandene Bildfreigabe zuerst ausdrücklich aufheben.")
    identifier=f"{room_id}Background"
    occupied={a.id for a in story.assets}
    while identifier in occupied:
        identifier += "_"
    ref=AssetRef(identifier,"scene",room_id,"background",
                 f"{source_id.strip()} / PNG SHA256 {sha256(source).hexdigest()}",room_image_digest(room))
    updated=replace(story,assets=(*story.assets,ref))
    validate_scene_assets(updated,document.rooms)
    return canonical_story_json(updated)


def approve_scene_image_edit(story_raw, before_raw, after_raw, room_id):
    """Keep the verified source identity when approving a reviewed native background edit."""
    story = parse_story_document(story_raw)
    before = parse_document(before_raw)
    after = parse_document(after_raw)
    validate_scene_assets(story, before.rooms)
    previous = next((r for r in before.rooms if r.name == room_id), None)
    changed = next((r for r in after.rooms if r.name == room_id), None)
    if previous is None or changed is None:
        raise ValueError("Bitte den bearbeiteten Story-Raum erneut wählen.")
    # This approval is solely for the selected painting and its animation.
    # It must never approve altered object art, logic or another room.
    restored = replace(changed, pixels=previous.pixels, palette=previous.palette,
                       palette_cycles=previous.palette_cycles, authored_background=previous.authored_background)
    if replace(after, rooms=tuple(restored if r is changed else r for r in after.rooms)) != before:
        raise ValueError("Die Bildänderung betrifft zusätzliche Projektressourcen. Bitte erneut prüfen.")
    ref = background_asset(story, room_id)
    updated = (replace(story, assets=tuple(replace(a, digest=room_image_digest(changed))
                                          if a is ref else a for a in story.assets))
               if ref else story)
    validate_scene_assets(updated, after.rooms)
    return canonical_story_json(updated) if ref else story_raw


def release_scene_image(story_raw, room_id):
    """Remove only the approval reference, retaining the native room painting."""
    story=parse_story_document(story_raw)
    ref=background_asset(story,room_id)
    if ref is None:
        raise ValueError("Für diesen Raum ist keine Bildfreigabe gespeichert.")
    return canonical_story_json(replace(story,assets=tuple(a for a in story.assets if a!=ref)))
