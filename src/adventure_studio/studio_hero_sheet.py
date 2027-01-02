"""Review a complete original hero design and its native directional movement."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from statistics import median
from tempfile import mkdtemp

from PIL import Image, ImageDraw

from .scumm_project import parse_document, canonical_json, _align_costume_room_palettes
from .scumm_costume import CostumeAsset, CostumeFrame, CostumeAnimation, CostumeDirection
from .studio_actors import render_costume_preview
from .studio_image_generation import check_generated_origin

DIRECTIONS=("E","W","S","N")
STANDARD={"init":4,"walk":8,"stand":12,"talk_start":16,"talk_stop":20,"gesture":24}

@dataclass(frozen=True)
class HeroReview:
    project:str
    ticket:tuple
    gallery:tuple
    count:int
    colors:int


def _axis_bands(occupied,count):
    """Split only at transparent gaps in an otherwise uneven drawn grid."""
    runs=[];start=None
    for i,visible in enumerate([*occupied,0]):
        if visible and start is None:start=i
        elif not visible and start is not None:runs.append((start,i));start=None
    if len(runs)<count:
        raise ValueError("Die einzelnen Posen müssen durch transparente Zwischenräume getrennt sein.")
    gaps=sorted(((b[0]-a[1],(a[1]+b[0])//2) for a,b in zip(runs,runs[1:])),reverse=True)
    cuts=[0,*sorted(x for _gap,x in gaps[:count-1]),len(occupied)]
    return tuple(zip(cuts,cuts[1:]))


def _tiles(data,columns):
    with Image.open(BytesIO(data),formats=["PNG"]) as source:
        if source.mode!="RGBA" and "transparency" not in source.info:
            raise ValueError("Bitte ein Sprite-Sheet mit transparentem Hintergrund verwenden.")
        im=source.convert("RGBA")
    mask=im.getchannel("A").point(lambda x:255 if x>=160 else 0)
    # Keep an accurately aligned source grid byte-for-byte identical to
    # the established preparation. A drawn source may have uneven margins.
    cells=[]
    for row in range(4):
        for col in range(columns):
            bounds=(round(col*im.width/columns),round(row*im.height/4),
                    round((col+1)*im.width/columns),round((row+1)*im.height/4))
            cell=im.crop(bounds)
            bbox=mask.crop(bounds).getbbox()
            if bbox is None or bbox[0]==0 or bbox[1]==0 or bbox[2]==cell.width or bbox[3]==cell.height:
                break
            cells.append(cell.crop(bbox))
        else:
            continue
        break
    if len(cells)==4*columns:return cells
    # Real Robot/Pilot drawings have transparent horizontal and vertical
    # gaps but cross a nominal equal-height/width boundary. Use the actual
    # gaps, as in the existing costume re-skin workflow, not cut silhouettes.
    cells=[]
    for top,bottom in _axis_bands(mask.getprojection()[1],4):
        band=mask.crop((0,top,im.width,bottom))
        for left,right in _axis_bands(band.getprojection()[0],columns):
            crop=im.crop((left,top,right,bottom))
            bbox=mask.crop((left,top,right,bottom)).getbbox()
            if bbox is None or bbox[0]==0 or bbox[1]==0 or bbox[2]==crop.width or bbox[3]==crop.height:
                raise ValueError("Bitte transparente Ränder um jede Pose wählen.")
            cells.append(crop.crop(bbox))
    return cells


def _fit(cells,columns,width,height):
    # A single scale within each sheet keeps the motion proportional. The
    # idle heights anchor the same character size in the companion sheet.
    scale=min((height-2)/median(c.height for c in cells[::columns]),
              min((width-2)/c.width for c in cells))
    result=[]
    for cell in cells:
        resized=cell.resize((max(1,round(cell.width*scale)),max(1,round(cell.height*scale))),Image.Resampling.BOX)
        if resized.height>height:raise ValueError("Eine Pose ist zu groß für die gewählte Framehöhe.")
        alpha=resized.getchannel("A").point(lambda x:255 if x>=160 else 0)
        rgba=resized.copy();rgba.putalpha(alpha)
        bounds=alpha.getbbox()
        if bounds is None:raise ValueError("Eine Pose ist nach der Größenanpassung nicht mehr sichtbar.")
        # Align the lower-body center, not the widest outstretched hand.
        mask=alpha.load();xs=[x for y in range(int(resized.height*.57),int(resized.height*.80)) for x in range(resized.width) if mask[x,y]]
        cx=round(median(xs)) if xs else (bounds[0]+bounds[2]-1)//2
        desired=width//2-cx
        x=max(-bounds[0],min(width-bounds[2],desired))
        canvas=Image.new("RGBA",(width,height))
        canvas.paste(rgba,(x,height-1-bounds[3]))
        result.append(canvas)
    return result


def _palette(cells,max_colors=31):
    visible=[p[:3] for im in cells for p in im.getdata() if p[3]]
    colors=Image.new("RGB",(len(visible),1));colors.putdata(visible)
    q=colors.quantize(colors=max_colors,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    source=q.getpalette();used=sorted(set(q.getdata()))
    opaque=[tuple(source[i*3:i*3+3]) for i in used]
    indexes={rgb: min(range(len(opaque)),key=lambda i:sum((a-b)**2 for a,b in zip(rgb,opaque[i])))+1 for rgb in set(visible)}
    palette=tuple([(0,0,0)]*17+opaque+[(0,0,0)]*(31-len(opaque)))
    return palette,[bytes(indexes[p[:3]] if p[3] else 0 for p in im.getdata()) for im in cells]


def _palette_reuse_candidates(doc,name,palette,indices,*,include_full=False,bound_actor=None):
    """Keep distinct source ink while reusing stable room colors when needed."""
    from .scumm_cue_condition import walk_cue_actions
    from .studio_screen_overlay import ScreenOverlayStep
    from .scumm_costume_room_palette import _overlay_used
    from .scumm_room_palette_actions import RoomColor, RoomLight, RoomPaletteTransfer
    from .scumm_palette_transition import RoomPaletteTransition

    visible=sorted({i for pixels in indices for i in pixels if i})
    original={i:palette[16+i] for i in visible}
    counts={i:sum(pixels.count(i) for pixels in indices) for i in visible}
    try:
        packed_rooms,_=_align_costume_room_palettes(doc)
    except ValueError as exc:
        if "Native room palette has no free COST color slots" not in str(exc):raise
        # The author may be repairing exactly such a shortage after importing
        # newer room/prop artwork. Match the available authored colors, then
        # require the candidate to pass the real native packing check.
        packed_rooms=doc.rooms
    related={actor.room for actor in doc.actors if actor.costume==name or actor.id==bound_actor}
    actor_ids={actor.id for actor in doc.actors if actor.costume==name or actor.id==bound_actor}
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
            if owner.room!=room.name and getattr(owner,"scope",None)!="game":continue
            if isinstance(step,ScreenOverlayStep):
                reserved.update(_overlay_used(step,room.palette,room.palette_cycles))
            elif isinstance(step,RoomColor):reserved.add(step.index)
            elif isinstance(step,(RoomLight,RoomPaletteTransition)):
                reserved.update(range(step.first,step.last+1))
            elif isinstance(step,RoomPaletteTransfer):reserved.update((step.source,step.target))
        possible={i:packed.palette[i] for i in range(17,min(255,len(packed.palette))) if i not in reserved}
        common=possible if common is None else {i:rgb for i,rgb in common.items() if possible.get(i)==rgb}
    available=sorted(set((common or {}).values()))
    if not available:return
    def distance(a,b):return sum((x-y)**2 for x,y in zip(a,b))
    nearest={i:min(available,key=lambda c:(distance(original[i],c),c)) for i in visible}
    priority=sorted(visible,key=lambda i:(-counts[i]**.5*distance(original[i],nearest[i]),i))
    # Full source palette was already tried. Retain the most visually
    # significant new colors and match the others to existing actual ink.
    for budget in range(len(priority) if include_full else len(priority)-1,-1,-1):
        chosen=set(priority[:budget])
        colors={i:original[i] if i in chosen else nearest[i] for i in visible}
        opaque=tuple(dict.fromkeys(colors[i] for i in visible))
        local={i:opaque.index(colors[i])+1 for i in visible}
        table=bytes([0]+[local.get(i,0) for i in range(1,256)])
        yield (tuple([(0,0,0)]*17+list(opaque)+[(0,0,0)]*(31-len(opaque))),
               [pixels.translate(table) for pixels in indices],len(set(opaque)&set(available)))


def prepare_hero_sheet(raw,costume_name,walk_data,talk_data,width,height,*,create_new=False,gesture_column=False,actor_id=None,source_sheets=()):
    doc=parse_document(raw)
    receipts=dict(source_sheets)
    for name,data in (("walk",walk_data),("speech",talk_data)):
        if name in receipts:check_generated_origin(receipts[name],(data,))
    if actor_id is not None and (not create_new or not any(a.id==actor_id for a in doc.actors)):
        raise ValueError("Bitte einen vorhandenen Actor für das neue Kostüm wählen.")
    old=next((c for c in doc.costumes if c.name==costume_name),None)
    if create_new:
        import re
        if not isinstance(costume_name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",costume_name):
            raise ValueError("Bitte eine gültige neue Costume-ID eingeben.")
        if any(c.name.casefold()==costume_name.casefold() for c in doc.costumes):
            raise ValueError("Diese Costume-ID existiert bereits. Bitte eine andere wählen.")
    else:
        if old is None or (old.name!=doc.ego_costume and not any(a.costume==old.name for a in doc.actors)):
            raise ValueError("Bitte eine vorhandene Spielfigur oder ein Actor-Kostüm wählen.")
        if {a.name:a.index for a in old.animations}!=STANDARD or old.layer_order!=("body",) or any(t.layers for a in old.animations for t in a.directions):
            raise ValueError("Diese Figur hat zusätzliche Animationen oder Ebenen. Die Standardbildbögen würden sie nicht vollständig ersetzen.")
        tracks={a.name:{d.direction:d.commands for d in a.directions} for a in old.animations}
        gesture=tracks["gesture"]
        if any(len(commands)!=1 for commands in gesture.values()):
            raise ValueError("Eine mehrschrittige vorhandene Geste braucht den Kostüm- und Animationseditor.")
        if gesture!=tracks["stand"] and not gesture_column:
            raise ValueError("Die vorhandene eigene Geste braucht die dritte Spalte des Sprechbildbogens.")
    if type(gesture_column) is not bool:raise ValueError("Bitte Signalgesten-Spalte eindeutig wählen.")
    if any(type(n) not in (int,float) or int(n)!=n or not 1<=n<=255 for n in (width,height)):
        raise ValueError("Bitte native Framegröße in ganzen Pixeln wählen.")
    width,height=int(width),int(height)
    if width<8 or height<12:raise ValueError("Die native Figur braucht ausreichend Platz für eine sichtbare Pose.")
    walk=_fit(_tiles(walk_data,4),4,width,height)
    speech_columns=3 if gesture_column else 2
    talk=_fit(_tiles(talk_data,speech_columns),speech_columns,width,height)
    def fit_palette(palette,indices):
        frames=[];tracks={name:[] for name in STANDARD}
        for i,direction in enumerate(DIRECTIONS):
            idle,contact,passing,reverse=[f"{direction}{letter}" for letter in ("Idle","ContactA","Passing","ContactB")]
            quiet,speaking=f"{direction}Quiet",f"{direction}Speak"
            signal=f"{direction}Signal" if gesture_column else idle
            ids=(idle,contact,passing,reverse,quiet,speaking)+((signal,) if gesture_column else ())
            images=indices[4*i:4*i+4]+indices[16+speech_columns*i:16+speech_columns*(i+1)]
            for identity,pixels in zip(ids,images):
                frames.append(CostumeFrame(identity,width,height,pixels,-width//2,1-height))
            motion=(contact,contact,passing,passing,reverse,reverse,passing,passing)
            commands={"init":(idle,),"walk":motion,"stand":(idle,),"talk_start":(speaking,quiet),
                      "talk_stop":(idle,),"gesture":(signal,)}
            for name,seq in commands.items():tracks[name].append(CostumeDirection(direction,seq,loop=name!="gesture"))
        costume=CostumeAsset(costume_name,palette,tuple(frames),tuple(CostumeAnimation(name,tuple(tracks[name]),slot) for name,slot in STANDARD.items()),source_sheets=source_sheets)
        if create_new:
            actors=tuple(replace(a,costume=costume_name) if a.id==actor_id else a for a in doc.actors)
            result=replace(doc,costumes=(*doc.costumes,costume),actors=actors,
                           ego_costume=doc.ego_costume if actor_id is not None else costume_name)
        else:
            result=replace(doc,costumes=tuple(costume if c.name==costume_name else c for c in doc.costumes))
        candidate=canonical_json(result)
        native=parse_document(candidate)
        _align_costume_room_palettes(native)
        return candidate,frames,len({p for f in frames for p in f.pixels if p})
    from itertools import chain
    source_palette,source_indices=_palette(walk+talk)
    candidates=chain(((source_palette,source_indices,0),),
                     _palette_reuse_candidates(doc,costume_name,source_palette,source_indices,bound_actor=actor_id))
    for palette,indices,_reused in candidates:
        try:
            candidate,frames,colors=fit_palette(palette,indices)
            break
        except ValueError as exc:
            if "Native room palette has no free COST color slots" not in str(exc):
                raise
    else:raise ValueError("Keine exportierbaren nativen Raumfarben für die Figur.")
    out=Path(mkdtemp(prefix="studio-directional-hero-"))
    gallery=[]
    # Playback previews use the actual native-size palette/frames, not the
    # high-resolution source sheet. Both moving and speaking tracks visible.
    for direction in DIRECTIONS:
        for track in ("walk","talk_start")+(("gesture",) if gesture_column else ()):
            path=out/f"{direction}-{track}.gif"
            render_costume_preview(candidate,costume_name,track,direction,140,path)
            gallery.append((str(path),f"{direction}: {track}"))
    ticket=(sha256(raw.encode()).hexdigest(),costume_name,sha256(walk_data).hexdigest(),
            sha256(talk_data).hexdigest(),width,height,create_new,gesture_column,actor_id,source_sheets)
    return HeroReview(candidate,ticket,tuple(gallery),len(frames),colors)

def adopt_hero_sheet(raw,costume_name,walk_data,talk_data,width,height,ticket,*,create_new=False,gesture_column=False,actor_id=None,source_sheets=()):
    review=prepare_hero_sheet(raw,costume_name,walk_data,talk_data,width,height,create_new=create_new,gesture_column=gesture_column,actor_id=actor_id,source_sheets=source_sheets)
    if ticket!=review.ticket:raise ValueError("Bitte die aktuellen Bildbögen erneut prüfen.")
    return review.project
