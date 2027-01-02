"""Review a complete painted object's shared image/hitbox footprint."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
from itertools import chain
from PIL import Image, ImageOps

from .scumm_project import parse_document, canonical_json
from .studio_object_asset import crop_transparent_object, mask_object_state
from .scumm_assets import ObjectImageState, MAX_OBJECT_IMAGE_STATE, _align_inventory_icon_palettes
from .scumm_cue_condition import walk_cue_actions
from .scumm_palette_transition import RoomPaletteTransition
from .scumm_room_palette_actions import RoomColor, RoomLight, RoomPaletteTransfer


@dataclass(frozen=True)
class FullObjectArtReview:
    project: str
    previews: tuple[tuple[Image.Image, str], ...]
    ticket: tuple
    states: int


def _static_slots(doc, room, pickup, key, object_id):
    # Protect the native costume allocation from an import replacing this
    # very object. A carried icon can otherwise occupy a spare slot needed
    # by an actor in a different room. Use the actual export allocation,
    # not an arbitrary extra palette cap; matching unchanged RGB is safe.
    # Reuse actual palette colors; artwork must not introduce unintended
    # palette effects. Inventory may be shown in every room.
    relevant = doc.rooms if pickup else (room,)
    names = {r.name for r in relevant}
    reserved = ({i for r in relevant for c in r.palette_cycles for i in range(c.first,c.last+1)}
                | {i for r in relevant for p in r.palette_sets for i,_ in p.changes} | {255})
    actions = chain((a for seq in doc.interaction_sequences if seq.room in names for a in walk_cue_actions(seq.steps)),
                    (a for cue in doc.room_cues if cue.room in names or cue.scope=="game"
                     for a in walk_cue_actions((*cue.steps,*cue.on_cancel))))
    for a in actions:
        if isinstance(a,(RoomLight,RoomPaletteTransition)):
            reserved.update(range(a.first,a.last+1))
        elif isinstance(a,RoomColor):
            reserved.add(a.index)
        elif isinstance(a,RoomPaletteTransfer):
            reserved.add(a.target)
    if doc.classic_presentation is not None:
        reserved.update(color.index for color in doc.classic_presentation.colors)
    if key is not None:
        reserved.add(key)
    from .scumm_project import _align_costume_room_palettes
    without_target = replace(doc,rooms=tuple(
        replace(r,hotspots=tuple(h for h in r.hotspots if h.id!=object_id)) if r.name==room.name else r
        for r in doc.rooms))
    try:
        packed_rooms,_ = _align_costume_room_palettes(without_target)
    except ValueError:
        # A draft can already have an unrelated unsatisfied native palette
        # constraint. Let artists repair it without consuming unused slots.
        occupied = {i for r in relevant for i in r.pixels}
        occupied.update(i for r in relevant for h in r.hotspots if not
                        (r.name==room.name and h.id==object_id)
                        for _,image in h.image_states() for i in image.pixels)
        reserved.update(i for i in range(len(room.palette)) if i not in occupied)
    else:
        original = {r.name:r for r in relevant}
        for packed in packed_rooms:
            before = original.get(packed.name)
            if before is not None:
                reserved.update(i for i,rgb in enumerate(before.palette)
                                if i<len(packed.palette) and packed.palette[i]!=rgb)
    slots = [i for i in range(len(room.palette)) if i not in reserved]
    # Prefer the room's existing common index to adding export-only icon colors.
    if pickup:
        common=[i for i in slots if all(i<len(r.palette) and r.palette[i]==room.palette[i] for r in relevant)]
        if common:
            slots=common
    if not slots:
        raise ValueError("Keine stabilen Farben für die neue Objektgrafik verfügbar.")
    return slots


def _image(data, size, crop_alpha=False):
    try:
        with Image.open(BytesIO(data),formats=["PNG"]) as im:
            if getattr(im,"n_frames",1)!=1:
                raise ValueError("Bitte ein statisches PNG für jeden Bildzustand wählen.")
            rgba=im.convert("RGBA")
            if crop_alpha:
                rgba=crop_transparent_object(rgba)
            if rgba.size==size:
                return rgba
            # Keep the art's proportions (transparent margins remain useful).
            fitted=ImageOps.contain(rgba,size,method=Image.Resampling.LANCZOS)
            canvas=Image.new("RGBA",size)
            canvas.paste(fitted,((size[0]-fitted.width)//2,(size[1]-fitted.height)//2))
            return canvas
    except (OSError,Image.DecompressionBombError) as exc:
        raise ValueError("PNG-Bildzustand konnte nicht gelesen werden.") from exc


def _mask_in_footprint(mask, old, size, x, y):
    if (old.x,old.y,old.width,old.height)==(x,y,*size):
        return mask
    canvas=Image.new("L",size)
    canvas.paste(Image.frombytes("L",(old.width,old.height),mask),(old.x-x,old.y-y))
    pixels=canvas.tobytes()
    if pixels.count(1)!=mask.count(1):
        raise ValueError("Neue Fläche würde gespeicherte Tiefenmasken abschneiden; Fläche oder Masken zuerst anpassen.")
    return pixels


def prepare_full_object_artwork(raw,room_name,object_id,x,y,width,height,base_from_room,sources,
                                crop_alpha=False, edit_polygons="", feather=0):
    doc=parse_document(raw)
    room=next((r for r in doc.rooms if r.name==room_name),None)
    old=next((h for h in room.hotspots if h.id==object_id),None) if room else None
    if old is None or old.sprite_pixels is None:
        raise ValueError("Bitte vorhandenes bemaltes Raumobjekt wählen.")
    # Dialogue controls have their own automatically wrapped layout.
    answers={c.object_id for rule in room.talk_rules for stage in (rule,*rule.stages) for c in stage.choices}
    if old.id in answers:
        raise ValueError("Bitte Antwortzeilen im Dialogeditor bearbeiten.")
    values=(x,y,width,height)
    if any(type(n) not in (int,float) or int(n)!=n for n in values):
        raise ValueError("Bitte ganzzahlige Raumkoordinaten und Abmessungen angeben.")
    x,y,width,height=map(int,values)
    if min(x,y)<0 or min(width,height)<=0 or x+width>room.geometry.room_width or y+height>room.geometry.room_height:
        raise ValueError("Die gemeinsame Bildfläche muss vollständig im Raum liegen.")
    # limit: native SCUMM sprite SMAP strips are eight pixels; existing room validation
    if width%8 or height%8:
        raise ValueError("Native Objektbildmaße müssen Vielfache von 8 Pixeln sein.")
    # Stock SCUMM v6 paints object images at horizontal strip boundaries.
    # An unaligned logical X silently draws left of the reviewed footprint.
    if x%8:
        raise ValueError("Native Objektbildfläche: X muss auf einem 8-Pixel-Streifen liegen (Vielfaches von 8).")
    # limit: native fixed classic inventory GUI icon slot in scumm_assets._validate.
    if old.pickup and (width>40 or height>16):
        raise ValueError("Inventarbild muss in den nativen 40 × 16 Platz passen.")
    sources=tuple(sources or ())
    existing=tuple(old.image_states())
    count=len(sources)+int(base_from_room)
    if not len(existing)<=count<=MAX_OBJECT_IMAGE_STATE:
        raise ValueError("Bitte alle bestehenden Bilder gemeinsam vorbereiten; kein Zustand darf verloren gehen.")
    if count>len(existing) and len(existing)==1 and (old.pickup or old.exit_destination or old.talk_lines
            or any(t.speaker_id==old.id for t in room.talk_rules) or any(r.target_id==old.id for r in room.use_rules)):
        raise ValueError("Neues IM02 benötigt ein Dekorationsobjekt ohne Use-Regel oder Ausgang.")
    size=(width,height)
    if crop_alpha and not old.pickup:
        raise ValueError("Transparente Außenränder nur bei Inventarobjekten entfernen.")
    if edit_polygons.strip() and (old.pickup or not base_from_room):
        raise ValueError("Bearbeitungsbereiche brauchen das unveränderte Raumgrundbild als IM01.")
    images=tuple(mask_object_state(_image(data,size,crop_alpha),edit_polygons,feather) for data in sources)
    palette=room.palette
    room_image=Image.frombytes("P",(room.geometry.room_width,room.geometry.room_height),room.pixels)
    room_image.putpalette(bytes(c for rgb in palette for c in rgb))
    background=room_image.crop((x,y,x+width,y+height))
    base_indices=background.tobytes()
    base_rgb=background.convert("RGB")
    key=old.object_background_key
    if old.pickup and any(image.getchannel("A").getextrema()[0]<128 for image in images):
        if key is None:
            key=0  # zero is the native transparent inventory icon slot
        elif key!=0:
            raise ValueError("Transparente Inventargrafik braucht Palettenplatz 0 als Hintergrundschlüssel.")
    slots=_static_slots(doc,room,old.pickup,key,object_id)
    lookup={}
    def nearest(rgb):
        if rgb not in lookup:
            lookup[rgb]=min(slots,key=lambda index:(sum((a-b)**2 for a,b in zip(rgb,palette[index])),index))
        return lookup[rgb]

    fitted=[]
    if base_from_room:
        fitted.append(base_indices)
    for image in images:
        indices=bytearray()
        for i,(r,g,b,a) in enumerate(image.getdata()):
            if a<128:
                indices.append(key if key is not None else base_indices[i])
                continue
            rgb=(r,g,b)
            if a<255:
                rgb=tuple((a*v+(255-a)*bg+127)//255 for v,bg in zip(rgb,palette[base_indices[i]]))
            # Leave unchanged underlying pixels byte-exact, including their
            # native palette identity. New colors never use animated slots.
            if not old.pickup and rgb==palette[base_indices[i]] and base_indices[i]!=key:
                indices.append(base_indices[i])
            else:
                indices.append(nearest(rgb))
        fitted.append(bytes(indices))

    # Keep the absolute native walk anchors, arrival, conditions and identity.
    updated=replace(old,x=x,y=y,width=width,height=height,
                    authored_sprite=True,authored_hotspot_position=True,authored_image_bounds=True,
                    authored_exit_position=old.authored_exit_position or bool(old.exit_destination),
                    object_background_key=key,
                    indexed_sprite_states=tuple(range(1,count+1)),
                    image_walk_points=tuple((n,old.x+old.image_walk_offset(n if n<=len(existing) else 1)[0]-x,
                                                old.y+old.image_walk_offset(n if n<=len(existing) else 1)[1]-y)
                                             for n in range(1,count+1)))
    previews=[]
    for number,pixels in enumerate(fitted,1):
        previous=old.image_state(number)
        masks=tuple(_mask_in_footprint(mask,old,size,x,y) for mask in previous.masks) if previous else ()
        updated=updated.with_image_state(number,ObjectImageState(pixels,masks))
        rendered=bytes(base_indices[i] if index==key else index for i,index in enumerate(pixels))
        art=Image.frombytes("P",size,rendered)
        art.putpalette(bytes(c for rgb in palette for c in rgb))
        frame=room_image.convert("RGB");frame.paste(art.convert("RGB"),(x,y))
        context=frame.crop((max(0,x-12),max(0,y-12),min(frame.width,x+width+12),min(frame.height,y+height+12)))
        dx,dy=updated.image_walk_offset(number)
        previews.append((context.resize((context.width*3,context.height*3),Image.Resampling.NEAREST),
                         f"IM{number:02} · {width} × {height} · Anlaufpunkt {x+dx},{y+dy}"))
    result=canonical_json(replace(doc,rooms=tuple(replace(room,hotspots=tuple(updated if h.id==object_id else h for h in room.hotspots))
                                                if r.name==room_name else r for r in doc.rooms)))
    _align_inventory_icon_palettes(parse_document(result).rooms)
    ticket=(sha256(raw.encode()).hexdigest(),room_name,object_id,x,y,width,height,base_from_room,
            tuple(sha256(data).hexdigest() for data in sources),crop_alpha,edit_polygons,feather)
    return FullObjectArtReview(result,tuple(previews),ticket,count)


def adopt_full_object_artwork(raw,room_name,object_id,x,y,width,height,base_from_room,sources,ticket,
                              crop_alpha=False,edit_polygons="",feather=0):
    review=prepare_full_object_artwork(raw,room_name,object_id,x,y,width,height,base_from_room,sources,
                                       crop_alpha,edit_polygons,feather)
    if review.ticket!=ticket:
        raise ValueError("Bitte die aktuelle Fläche und alle Bilder erneut prüfen.")
    return review.project
