"""Prepare a new painted room and exact background-based clickable props."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO

from PIL import Image, ImageOps, ImageDraw

from .scumm_project import parse_document, canonical_json
from .studio_shared_artwork import ArtSource, prepare_shared_artwork
from .studio_indexed_palette import IndexedArtwork
from .studio_indexed_object_review import apply_indexed_object, review_indexed_object


@dataclass(frozen=True)
class RoomArtReview:
    project: str
    image: Image.Image
    ticket: tuple


def room_art_objects(raw, room_name):
    doc = parse_document(raw)
    room = next((r for r in doc.rooms if r.name == room_name), None)
    if room is None:
        return []
    answers = {choice.object_id for talk in room.talk_rules for choice in talk.choices}
    answers.update(choice.object_id for talk in room.talk_rules for stage in talk.stages for choice in stage.choices)
    return [(f"{h.label} ({h.id})", h.id) for h in room.hotspots
            if h.sprite_pixels is not None and not h.pickup and not h.talk_lines
            and h.open_sprite_pixels is None and h.third_sprite_pixels is None and not h.extra_image_states
            and h.id not in answers
            and not any(t.speaker_id == h.id for t in room.talk_rules)
            and not any(rule.target_id == h.id for rule in room.use_rules)]


def _room_image(room):
    im = Image.frombytes("P", (room.geometry.room_width, room.geometry.room_height), bytes(room.pixels))
    im.putpalette(bytes(c for rgb in room.palette for c in rgb))
    return im


def prepare_scene_artwork(raw, room_name, source, fit_height, objects):
    doc = parse_document(raw)
    room = next((r for r in doc.rooms if r.name == room_name), None)
    if room is None:
        raise ValueError("Bitte Raum wählen.")
    objects = tuple(objects or ())
    allowed = {identity for _,identity in room_art_objects(raw, room_name)}
    if not set(objects) <= allowed or len(set(objects)) != len(objects):
        raise ValueError("Bitte nur vorhandene statische Klickobjekte oder freie Ausgänge wählen.")
    candidate = raw
    width,height=room.geometry.room_width,room.geometry.room_height
    if source:
        if room.authored_background or room.palette_cycles:
            raise ValueError("Diese Einrichtung ist für einen neuen Raum ohne eigene Kulisse bestimmt. Vorhandene Gemälde mit den regulären Importwerkzeugen bearbeiten.")
        if type(fit_height) not in (int,float) or int(fit_height)!=fit_height or not 1<=fit_height<=height:
            raise ValueError("Bitte eine gültige Höhe des sichtbaren Spielbilds angeben.")
        fit_height=int(fit_height)
        try:
            with Image.open(BytesIO(source),formats=["PNG"]) as im:
                if getattr(im,"n_frames",1)!=1 or im.convert("RGBA").getchannel("A").getextrema()!=(255,255):
                    raise ValueError("Bitte ein deckendes statisches PNG wählen.")
                adapted=ImageOps.fit(im.convert("RGB"),(width,fit_height),method=Image.Resampling.LANCZOS,centering=(.5,1.0))
        except (OSError,Image.DecompressionBombError) as exc:
            raise ValueError("PNG-Datei konnte nicht gelesen werden.") from exc
        canvas=Image.new("RGB",(width,height))
        canvas.paste(adapted,(0,0))
        if fit_height<height:
            floor=adapted.crop((0,max(0,fit_height-28),width,fit_height)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            canvas.paste(floor.resize((width,height-fit_height),Image.Resampling.BICUBIC),(0,fit_height))
        # A newly generated room starts with the fixture palette. Inherit
        # only an existing compatible tail, leaving every original slot and
        # every other room unchanged, so carried inventory remains aligned.
        template=next((r for r in doc.rooms if r.name!=room_name and r.authored_background
                       and r.palette[:len(room.palette)]==room.palette and len(r.palette)>len(room.palette)),None)
        if template is not None:
            room=replace(room,palette=template.palette)
            candidate=canonical_json(replace(doc,rooms=tuple(room if r.name==room_name else r for r in doc.rooms)))
        buf=BytesIO();canvas.save(buf,format="PNG")
        candidate=prepare_shared_artwork(candidate,(ArtSource(room_name,buf.getvalue()),)).project
        room=next(r for r in parse_document(candidate).rooms if r.name==room_name)
    elif not objects:
        raise ValueError("Bitte ein neues Originalbild oder mindestens einen Klickbereich für Ausschnitte wählen.")
    for identity in objects:
        hotspot=next(h for h in room.hotspots if h.id==identity)
        image=_room_image(room).crop((hotspot.x,hotspot.y,hotspot.x+hotspot.width,hotspot.y+hotspot.height))
        art=IndexedArtwork(hotspot.width,hotspot.height,room.palette,image.tobytes())
        bmp=art.bmp();checked=review_indexed_object(candidate,bmp,room_name,identity,1)
        candidate=apply_indexed_object(candidate,bmp,room_name,identity,1,checked.ticket)
    result=next(r for r in parse_document(candidate).rooms if r.name==room_name)
    ticket=(sha256(raw.encode()).hexdigest(),room_name,sha256(source).hexdigest() if source else None,fit_height,objects)
    preview=_room_image(result).convert("RGB")
    draw=ImageDraw.Draw(preview)
    for h in result.hotspots:
        if h.id in objects:
            draw.rectangle((h.x,h.y,h.x+h.width-1,h.y+h.height-1),outline=(255,190,75))
    return RoomArtReview(candidate,preview,ticket)


def adopt_scene_artwork(raw,room_name,source,fit_height,objects,ticket):
    review=prepare_scene_artwork(raw,room_name,source,fit_height,objects)
    if review.ticket!=ticket:
        raise ValueError("Bitte das aktuelle Bild, die Klickbereiche und das Projekt erneut prüfen.")
    return review.project
