"""Prepare a new painted room and exact background-based clickable props."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO

from PIL import Image, ImageOps, ImageDraw

from .scumm_project import parse_document, canonical_json, RoomCue
from .scumm_room_palette_actions import RoomColor
from .studio_shared_artwork import ArtSource, prepare_shared_artwork
from .studio_indexed_palette import IndexedArtwork
from .studio_indexed_object_review import apply_indexed_object, review_indexed_object
from .story_fixture_image import _PALETTE as STORY_FIXTURE_PALETTE, _room_pixels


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


def new_scene_artwork_target(room):
    # Shared inventory/art colors can mark untouched generated rooms as
    # authored to persist the palette extension. Pixel identity still
    # distinguishes an unpainted generated scene from a real painting.
    width,height=room.geometry.room_width,room.geometry.room_height
    fixture_only=(height==200 and room.palette[:len(STORY_FIXTURE_PALETTE)]==STORY_FIXTURE_PALETTE
                  and room.pixels in (_room_pixels(width,False),_room_pixels(width,True)))
    return (not room.authored_background or fixture_only) and not room.palette_cycles


def prepare_scene_artwork(raw, room_name, source, fit_height, objects, inherit_ui_colors=True):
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
        if not new_scene_artwork_target(room):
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
        # A generated new room may have acquired extra inventory colors
        # while older painted rooms already had a full common art bank.
        # Those colors are appended to the painted palettes, not placed at
        # their original fixture indices. Match and translate only the
        # untouched generated room; never move authored palette references.
        if (template is None and room.palette[:len(STORY_FIXTURE_PALETTE)]==STORY_FIXTURE_PALETTE
                and not room.palette_sets and room.room_trns_index is None
                and not any(h.authored_sprite or h.indexed_sprite_states or h.object_background_key is not None
                            for h in room.hotspots)
                and not any(c.room==room_name or c.scope=="game" for c in doc.room_cues)
                and not any(s.room==room_name and not s.story_generated for s in doc.interaction_sequences)):
            template=next((r for r in doc.rooms if r.name!=room_name and r.authored_background
                           and r.palette[:len(STORY_FIXTURE_PALETTE)]==STORY_FIXTURE_PALETTE
                           and len(r.palette)>len(room.palette) and set(room.palette)<=set(r.palette)),None)
            if template is not None:
                mapping=bytes(template.palette.index(rgb) if template.palette[i]!=rgb else i
                              for i,rgb in enumerate(room.palette))
                hotspots=[]
                for hotspot in room.hotspots:
                    for number,image in hotspot.image_states():
                        hotspot=hotspot.with_image_state(number,replace(image,pixels=bytes(mapping[i] for i in image.pixels)))
                    hotspots.append(hotspot)
                room=replace(room,pixels=bytes(mapping[i] for i in room.pixels),hotspots=tuple(hotspots))
        # More than one new Story room can coexist before any is painted.
        # Bring every untouched generated fixture into the same existing bank
        # first. Otherwise a single short fixture palette erases the common
        # art slots and an already full painted bank has no appendable slots.
        # Never change an existing authored painting or its palette entries.
        other_fixtures={}
        if template is not None:
            room=replace(room,palette=template.palette)
            for other in doc.rooms:
                if (other.name==room_name or other.palette==template.palette
                        or other.palette[:len(STORY_FIXTURE_PALETTE)]!=STORY_FIXTURE_PALETTE
                        or not set(other.palette)<=set(template.palette)
                        or other.geometry.room_height!=200
                        or other.pixels not in (_room_pixels(other.geometry.room_width,False),
                                               _room_pixels(other.geometry.room_width,True))
                        or other.palette_cycles or other.palette_sets or other.room_trns_index is not None
                        or any(h.authored_sprite or h.indexed_sprite_states or h.object_background_key is not None
                               for h in other.hotspots)
                        or any(c.room==other.name or c.scope=="game" for c in doc.room_cues)
                        or any(s.room==other.name and not s.story_generated for s in doc.interaction_sequences)):
                    continue
                mapping=bytes(template.palette.index(rgb) if template.palette[i]!=rgb else i
                              for i,rgb in enumerate(other.palette))
                hotspots=[]
                for hotspot in other.hotspots:
                    for number,image in hotspot.image_states():
                        hotspot=hotspot.with_image_state(number,replace(image,pixels=bytes(mapping[i] for i in image.pixels)))
                    hotspots.append(hotspot)
                other_fixtures[other.name]=replace(other,palette=template.palette,
                    pixels=bytes(mapping[i] for i in other.pixels),hotspots=tuple(hotspots),authored_background=True)
        # The generated wide-room fixture may include a demonstration walk
        # to x=540. A painted scene is an authored room, not that fixture:
        # retain its entry position, movement geometry and any camera cues.
        room=replace(room,demo_walk_to_x=None,demo_walk_to_y=None)
        cues=list(doc.room_cues)
        if inherit_ui_colors and template is not None and not (doc.classic_presentation and doc.classic_presentation.colors):
            profile=next((c for c in cues if c.room==template.name and c.start_on_entry
                          and not c.repeat_until_stopped and c.steps and not c.on_cancel
                          and all(isinstance(step,RoomColor) and 0<=step.index<16 for step in c.steps)),None)
            if profile:
                if any(c.room==room_name and (c.label.casefold()==profile.label.casefold() or
                           c.start_on_entry and any(isinstance(step,RoomColor) and 0<=step.index<16 for step in c.steps)) for c in cues):
                    raise ValueError("Dieser Raum besitzt bereits Bedienleisten-Farbaktionen. Bitte die Vorlage abwählen.")
                occupied={c.id for c in cues if c.room==room_name or c.scope=="game"}
                index=1
                while f"Cue{index}" in occupied: index+=1
                cues.append(RoomCue(room_name,f"Cue{index}",profile.label,profile.steps,start_on_entry=True))
        candidate=canonical_json(replace(doc,rooms=tuple(room if r.name==room_name else other_fixtures.get(r.name,r)
                                                          for r in doc.rooms),
                                         room_cues=tuple(cues)))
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
    ticket=(sha256(raw.encode()).hexdigest(),room_name,sha256(source).hexdigest() if source else None,fit_height,objects,inherit_ui_colors)
    preview=_room_image(result).convert("RGB")
    draw=ImageDraw.Draw(preview)
    for h in result.hotspots:
        if h.id in objects:
            draw.rectangle((h.x,h.y,h.x+h.width-1,h.y+h.height-1),outline=(255,190,75))
    return RoomArtReview(candidate,preview,ticket)


def adopt_scene_artwork(raw,room_name,source,fit_height,objects,ticket,inherit_ui_colors=True):
    review=prepare_scene_artwork(raw,room_name,source,fit_height,objects,inherit_ui_colors)
    if review.ticket!=ticket:
        raise ValueError("Bitte das aktuelle Bild, die Klickbereiche und das Projekt erneut prüfen.")
    return review.project
