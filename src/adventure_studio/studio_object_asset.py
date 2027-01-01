"""Story-bound painted inventory and puzzle-state artwork."""
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .scumm_project import parse_document
from .story import AssetRef
from .story_document import parse_story_document, canonical_story_json


def object_story_target(story, room, identity):
    item = next((i for i in story.items if i.scene_id == room.name and i.id == identity), None)
    if item:
        return "item", item.id, "object_sprite", item
    hotspot = next((h for h in room.hotspots if h.id == identity), None)
    if hotspot is None:
        return None
    puzzles = [p for p in story.puzzles if p.scene_id == room.name and (
        (p.opens_scene_id is not None and hotspot.exit_destination == p.opens_scene_id
         and (identity.startswith("DoorRoute") or identity == "Door" or
              (identity.startswith("Door") and identity[4:].isdigit()))) or
        (p.opens_scene_id is None and identity == f"DoorLocal{p.id}"))]
    if len(puzzles) == 1:
        return "puzzle", puzzles[0].id, "object_states", puzzles[0]
    return None


def object_asset(story, room, identity):
    target = object_story_target(story, room, identity)
    return next((a for a in story.assets if target and
                 (a.target_kind, a.target_id, a.asset_kind) == target[:3]), None)


def object_image_digest(room, hotspot):
    if not hotspot.authored_sprite or not hotspot.image_states():
        raise ValueError(f"{hotspot.id}: Keine freigegebene eigene Objektgrafik vorhanden.")
    # Only the actual owned image content, palette slots and dimensions
    # are part of the approval; walk points and dialogue remain editable.
    images = []
    for state, image in hotspot.image_states():
        indices = sorted(set(image.pixels))
        images.append((state, sha256(image.pixels).hexdigest(),
                       [(i, room.palette[i]) for i in indices],
                       [sha256(mask).hexdigest() for mask in image.masks]))
    body = (hotspot.width, hotspot.height, hotspot.object_background_key, images)
    return sha256(json.dumps(body, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def validate_object_asset(story, rooms, ref):
    found = [(room, h) for room in rooms for h in room.hotspots
             if (target := object_story_target(story, room, h.id)) and
             target[:3] == (ref.target_kind, ref.target_id, ref.asset_kind)]
    if len(found) != 1 or object_image_digest(*found[0]) != ref.digest:
        raise ValueError(f"{ref.target_id}: Die freigegebene Objektgrafik fehlt oder wurde geändert. "
                         "Im Objektbildauftrag die Freigabe prüfen oder ausdrücklich aufheben.")


def bind_object_images(story_raw, painted_raw, room_name, identity, sources, origin):
    story = parse_story_document(story_raw)
    room = next(r for r in parse_document(painted_raw).rooms if r.name == room_name)
    target = object_story_target(story, room, identity)
    if target is None or object_asset(story, room, identity):
        raise ValueError("Bitte einen Story-Gegenstand oder Rätselzustand ohne bestehende Bildfreigabe wählen.")
    if not sources or not origin.strip():
        raise ValueError("Bitte Original-PNG und Herkunft angeben.")
    hotspot = next(h for h in room.hotspots if h.id == identity)
    identifier = target[1] + "ObjectArtwork"
    occupied = {a.id for a in story.assets}
    while identifier in occupied:
        identifier += "_"
    ref = AssetRef(identifier, *target[:3],
                   origin.strip() + " / Original-PNG SHA256 " +
                   ", ".join(sha256(data).hexdigest() for data in sources),
                   object_image_digest(room, hotspot))
    updated = replace(story, assets=(*story.assets, ref))
    validate_object_asset(updated, parse_document(painted_raw).rooms, ref)
    return canonical_story_json(updated)


def release_object_images(story_raw, raw, room_name, identity):
    story = parse_story_document(story_raw)
    room = next(r for r in parse_document(raw).rooms if r.name == room_name)
    ref = object_asset(story, room, identity)
    if ref is None:
        raise ValueError("Für dieses Objekt ist keine Bildfreigabe gespeichert.")
    return canonical_story_json(replace(story, assets=tuple(a for a in story.assets if a != ref)))


def object_image_request(story_raw, raw, room_name, identity, bounds=None):
    story = parse_story_document(story_raw)
    room = next(r for r in parse_document(raw).rooms if r.name == room_name)
    hotspot = next(h for h in room.hotspots if h.id == identity)
    target = object_story_target(story, room, identity)
    if target is None:
        return ""
    kind, id_, _, obj = target
    scene = next(s for s in story.scenes if s.id == room_name)
    request = {
        "scene": {"id": scene.id, "title": scene.title, "description": scene.description},
        "target_kind": kind, "target_id": id_, "native_object": identity,
        "label": obj.name if kind == "item" else obj.target_label or hotspot.label,
        "description": obj.description if kind == "item" else obj.target_description or obj.title,
        "actual_footprint": list(bounds or (hotspot.x, hotspot.y, hotspot.width, hotspot.height)),
        "existing_image_states": len(tuple(hotspot.image_states())),
        "art_direction": ("Eigenständige, klar erkennbare Pixel-Art-Grafik als einzelner Gegenstand "
                          "auf echtem transparentem Hintergrund; ohne Schrift oder Rahmen. "
                          "Der Gegenstand muss auch in der tatsächlichen kleinen Inventarfläche lesbar sein."
                          if kind == "item" else
                          "Die bereitgestellte Raumreferenz exakt in gleicher Perspektive, Beleuchtung "
                          "und Bildkomposition bearbeiten. Nur den beschriebenen Rätselzustand verändern, "
                          "keine Figuren oder Schrift hinzufügen. Das unveränderte Grundbild stammt aus der Kulisse."),
    }
    if kind == "puzzle":
        request["solved_state"] = obj.title
        request["required_items"] = [i.name for i in story.items if i.id in obj.requires]
    return json.dumps(request, ensure_ascii=False, indent=2)


def object_room_reference(raw, room_name, identity, bounds=None, scale=6):
    room = next(r for r in parse_document(raw).rooms if r.name == room_name)
    hotspot = next(h for h in room.hotspots if h.id == identity)
    x, y, w, h = bounds or (hotspot.x, hotspot.y, hotspot.width, hotspot.height)
    if any(type(n) not in (int,float) or int(n) != n for n in (x,y,w,h)):
        raise ValueError("Bitte ganzzahlige Raumkoordinaten verwenden.")
    x,y,w,h = map(int,(x,y,w,h))
    if min(x,y)<0 or min(w,h)<=0 or x+w>room.geometry.room_width or y+h>room.geometry.room_height:
        raise ValueError("Die Referenzfläche muss vollständig im Raum liegen.")
    image = Image.frombytes("P", (room.geometry.room_width, room.geometry.room_height), room.pixels)
    image.putpalette(bytes(c for rgb in room.palette for c in rgb))
    return image.crop((x,y,x+w,y+h)).convert("RGB").resize((w*scale,h*scale),Image.Resampling.NEAREST)


def crop_transparent_object(image):
    bounds = image.getchannel("A").point(lambda a: 255 if a >= 128 else 0).getbbox()
    if not bounds:
        raise ValueError("Das Original-PNG enthält keine ausreichend deckenden Bildteile.")
    return image.crop(bounds)


def mask_object_state(image, polygons, feather):
    """Apply authored edit bounds to an opaque provider-returned state."""
    if not polygons.strip():
        return image
    w,h=image.size
    mask=Image.new("L",image.size)
    draw=ImageDraw.Draw(mask)
    for line in polygons.splitlines():
        if not line.strip():
            continue
        try:
            points=[tuple(map(int,point.strip().split(","))) for point in line.split(";")]
        except ValueError as exc:
            raise ValueError("Bearbeitungsbereich: je Zeile x,y; x,y; x,y (mindestens drei Punkte).") from exc
        if len(points)<3 or any(len(p)!=2 or not (0<=p[0]<w and 0<=p[1]<h) for p in points):
            raise ValueError("Bearbeitungsbereich: mindestens drei Punkte innerhalb der nativen Bildfläche.")
        draw.polygon(points,fill=255)
    if mask.getbbox() is None:
        raise ValueError("Der Bearbeitungsbereich ist leer.")
    if feather:
        if not 0<=feather<=4:
            raise ValueError("Weicher Rand muss zwischen 0 und 4 nativen Pixeln liegen.")
        mask=mask.filter(ImageFilter.GaussianBlur(feather))
    image=image.copy()
    image.putalpha(ImageChops.multiply(image.getchannel("A"),mask))
    return image
