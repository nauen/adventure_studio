"""Refit original character art without altering its authored animation tracks."""
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp
from PIL import Image
from io import BytesIO

from .scumm_project import parse_document, canonical_json, _align_costume_room_palettes
from .studio_hero_sheet import _fit, _palette
from .scumm_cue_condition import walk_cue_actions
from .studio_screen_overlay import ScreenOverlayStep
from .scumm_costume_room_palette import _overlay_used
from .studio_actors import render_costume_preview

@dataclass(frozen=True)
class SkinReview:
    project:str
    ticket:tuple
    gallery:tuple
    count:int
    colors:int
    reused:int


def skin_assignments(raw,name):
    costume=next((c for c in parse_document(raw).costumes if c.name==name),None)
    if costume is None:raise ValueError("Bitte ein vorhandenes Figurenkostüm wählen.")
    # Keep one immutable identity row per already authored frame. Cell
    # numbers are one-based in the same row-major order as the PNG grid.
    return [[frame.id,"Stand/Sprechen",0,False] for frame in costume.frames]


def _separate_poses(data,columns,rows=4):
    # Generated gestures can reach outside an equal-width cell while still
    # having generous transparent space between actual figures.
    with Image.open(BytesIO(data),formats=["PNG"]) as source:
        if source.mode!="RGBA" and "transparency" not in source.info:
            raise ValueError("Bitte einen transparenten Figurenbogen wählen.")
        im=source.convert("RGBA")
    result=[]
    for row in range(rows):
        band=im.crop((0,round(row*im.height/rows),im.width,round((row+1)*im.height/rows)))
        mask=band.getchannel("A").point(lambda x:255 if x>=160 else 0)
        run=[];start=None
        for i,occupied in enumerate([*mask.getprojection()[0],0]):
            if occupied and start is None:start=i
            elif not occupied and start is not None:run.append((start,i));start=None
        if len(run)<columns:raise ValueError("Die einzelnen Posen müssen durch transparente Zwischenräume getrennt sein.")
        gaps=sorted(((b[0]-a[1],(a[1]+b[0])//2) for a,b in zip(run,run[1:])),reverse=True)
        boundaries=[0,*sorted(x for _gap,x in gaps[:columns-1]),band.width]
        for x,y in zip(boundaries,boundaries[1:]):
            cell=band.crop((x,0,y,band.height))
            bounds=cell.getchannel("A").point(lambda a:255 if a>=160 else 0).getbbox()
            if bounds is None or bounds[1]==0 or bounds[3]==cell.height:
                raise ValueError("Eine Pose ist leer oder berührt die nächste Zeile.")
            result.append(cell.crop(bounds))
    return result


def prepare_costume_skin(raw,name,stand_data,gesture_data,assignments,*,stand_rows=4):
    doc=parse_document(raw)
    old=next((c for c in doc.costumes if c.name==name),None)
    if old is None:raise ValueError("Bitte vorhandenes Figurenkostüm wählen.")
    if (old.palette_first,old.palette_last)!=(16,47):
        raise ValueError("Für dieses Werkzeug eine native 32-Farben-Costume wählen.")
    sizes={(f.width,f.height) for f in old.frames}
    if len(sizes)!=1:raise ValueError("Die vorhandene Bildfolge verwendet mehrere Framegrößen. Eine gemeinsame Bildgröße wählen.")
    width,height=next(iter(sizes))
    stand=_fit(_separate_poses(stand_data,2,stand_rows),2,width,height)
    gestures=_fit(_separate_poses(gesture_data,4),4,width,height) if gesture_data else []
    pictures={"Stand/Sprechen":stand,"Gesten":gestures}
    ids={f.id for f in old.frames};mapping={}
    for row in assignments or ():
        if len(row)!=4:raise ValueError("Je Frame-ID Bildbogen, Zellnummer und Spiegelung angeben.")
        frame,sheet,cell,flip=row
        if frame not in ids or frame in mapping or sheet not in pictures:
            raise ValueError("Bitte jede vorhandene Frame-ID genau einmal mit einem Bildbogen zuordnen.")
        if type(cell) not in (int,float) or int(cell)!=cell or not 1<=int(cell)<=len(pictures[sheet]):
            raise ValueError(f"{frame}: Bitte eine vorhandene Zellnummer wählen.")
        if type(flip) is not bool:raise ValueError(f"{frame}: Spiegelung muss Ja/Nein sein.")
        mapping[frame]=(sheet,int(cell),flip)
    if set(mapping)!=ids:raise ValueError("Bitte sämtliche vorhandenen Frame-IDs zuordnen.")
    initial,indices=_palette(stand+gestures)
    visible=sorted({i for pixels in indices for i in pixels if i})
    original={i:initial[16+i] for i in visible}
    counts={i:sum(pixels.count(i) for pixels in indices) for i in visible}
    # Reuse actual stable room colors first for the closest-looking ink.
    # This preserves much richer source artwork than throwing away all
    # colors simply because the few unused room slots are nearly full.
    packed_rooms,_=_align_costume_room_palettes(doc)
    related={actor.room for actor in doc.actors if actor.costume==name}
    actor_ids={actor.id for actor in doc.actors if actor.costume==name}
    steps=[(owner,step) for owner in (*doc.interaction_sequences,*doc.room_cues)
           for step in walk_cue_actions((*owner.steps,*getattr(owner,"on_cancel",())))]
    if not related or doc.ego_costume==name or any(
        type(step).__name__ in ("SwitchPlayerStep","TransferActorZClipStep","PlaceActorAtObjectStep","ActorCostumeStep")
        and (getattr(step,"actor_id",None) in actor_ids or getattr(step,"costume",None)==name)
        for _,step in steps):
        related={room.name for room in doc.rooms}
    common=None
    for room in doc.rooms:
        if room.name not in related:continue
        packed=next(p for p in packed_rooms if p.name==room.name)
        reserved={i for cycle in room.palette_cycles for i in range(cycle.first,cycle.last+1)}
        reserved.update(i for variant in room.palette_sets for i,_ in variant.changes)
        for owner,step in steps:
            if owner.room==room.name and isinstance(step,ScreenOverlayStep):
                reserved.update(_overlay_used(step,room.palette,room.palette_cycles))
        possible={i:packed.palette[i] for i in range(17,min(255,len(packed.palette))) if i not in reserved}
        common=possible if common is None else {i:rgb for i,rgb in common.items() if possible.get(i)==rgb}
    available=sorted(set((common or {}).values()))
    if not available:raise ValueError("Keine stabilen Raumfarben für die Figur vorhanden.")
    def distance(a,b):
        return sum((x-y)**2 for x,y in zip(a,b))
    nearest={i:min(available,key=lambda c:(distance(original[i],c),c)) for i in visible}
    priority=sorted(visible,key=lambda i:(-counts[i]**.5*distance(original[i],nearest[i]),i))
    for budget in range(len(priority),-1,-1):
        chosen=set(priority[:budget])
        colors={i:original[i] if i in chosen else nearest[i] for i in visible}
        opaque=tuple(dict.fromkeys(colors[i] for i in visible))
        local={i:opaque.index(colors[i])+1 for i in visible}
        table=bytes([0]+[local.get(i,0) for i in range(1,256)])
        palette=tuple([(0,0,0)]*17+list(opaque)+[(0,0,0)]*(31-len(opaque)))
        frames=[]
        for frame in old.frames:
            sheet,cell,flip=mapping[frame.id]
            idx=indices[(0 if sheet=="Stand/Sprechen" else len(stand))+cell-1].translate(table)
            if flip:idx=b"".join(idx[y*width:(y+1)*width][::-1] for y in range(height))
            frames.append(replace(frame,pixels=idx))
        costume=replace(old,palette=old.palette[:17]+palette[17:48]+old.palette[48:],frames=tuple(frames))
        candidate=canonical_json(replace(doc,costumes=tuple(costume if c.name==old.name else c for c in doc.costumes)))
        try:
            _align_costume_room_palettes(parse_document(candidate))
            break
        except ValueError as exc:
            if "Native room palette has no free COST color slots" not in str(exc):raise
    else:raise ValueError("Keine exportierbare gemeinsame Figurenpalette.")
    out=Path(mkdtemp(prefix="studio-costume-art-"))
    gallery=[]
    for a in costume.animations:
        # All existing non-idle gesture tracks remain exactly bound. Show
        # representative first direction per animation, and each KeyTalk
        # direction if present, without demanding variant-level tests.
        for direction in a.directions:
            path=out/f"{a.name}-{direction.direction}.gif"
            render_costume_preview(candidate,old.name,a.name,direction.direction,180,path)
            gallery.append((str(path),f"{a.name} · {direction.direction}"))
    ticket=(sha256(raw.encode()).hexdigest(),name,sha256(stand_data).hexdigest(),
            sha256(gesture_data).hexdigest() if gesture_data else None,stand_rows,tuple(sorted(mapping.items())))
    return SkinReview(candidate,ticket,tuple(gallery),len(frames),len(opaque),len(set(opaque)&set(available)))

def adopt_costume_skin(raw,name,stand_data,gesture_data,assignments,ticket):
    review=prepare_costume_skin(raw,name,stand_data,gesture_data,assignments)
    if ticket!=review.ticket:raise ValueError("Bitte die aktuellen Bilder und Zuordnungen erneut prüfen.")
    return review.project
