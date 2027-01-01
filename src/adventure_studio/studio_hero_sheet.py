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

DIRECTIONS=("E","W","S","N")
STANDARD={"init":4,"walk":8,"stand":12,"talk_start":16,"talk_stop":20,"gesture":24}

@dataclass(frozen=True)
class HeroReview:
    project:str
    ticket:tuple
    gallery:tuple
    count:int
    colors:int


def _tiles(data,columns):
    with Image.open(BytesIO(data),formats=["PNG"]) as source:
        if source.mode!="RGBA" and "transparency" not in source.info:
            raise ValueError("Bitte ein Sprite-Sheet mit transparentem Hintergrund verwenden.")
        im=source.convert("RGBA")
    cells=[]
    for row in range(4):
        for col in range(columns):
            cell=im.crop((round(col*im.width/columns),round(row*im.height/4),
                          round((col+1)*im.width/columns),round((row+1)*im.height/4)))
            bbox=cell.getchannel("A").point(lambda x:255 if x>=160 else 0).getbbox()
            if bbox is None:raise ValueError("Jede Rasterzelle braucht eine sichtbare Figur.")
            if bbox[0]==0 or bbox[1]==0 or bbox[2]==cell.width or bbox[3]==cell.height:
                raise ValueError("Eine Pose berührt die Zellgrenze. Bitte ein gleichmäßiges Raster mit transparentem Rand wählen.")
            cells.append(cell.crop(bbox))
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


def prepare_hero_sheet(raw,costume_name,walk_data,talk_data,width,height,*,create_new=False):
    doc=parse_document(raw)
    old=next((c for c in doc.costumes if c.name==costume_name),None)
    if create_new:
        import re
        if not isinstance(costume_name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",costume_name):
            raise ValueError("Bitte eine gültige neue Costume-ID eingeben.")
        if any(c.name.casefold()==costume_name.casefold() for c in doc.costumes):
            raise ValueError("Diese Costume-ID existiert bereits. Bitte eine andere wählen.")
    else:
        if old is None or old.name!=doc.ego_costume:
            raise ValueError("Bitte die aktuell gewählte eigene Spielfigur als Ziel auswählen.")
        if {a.name:a.index for a in old.animations}!=STANDARD or old.layer_order!=("body",) or any(t.layers for a in old.animations for t in a.directions):
            raise ValueError("Diese Spielfigur hat zusätzliche Animationen oder Ebenen. Die Standardbildbögen würden sie nicht vollständig ersetzen.")
    if any(type(n) not in (int,float) or int(n)!=n or not 1<=n<=255 for n in (width,height)):
        raise ValueError("Bitte native Framegröße in ganzen Pixeln wählen.")
    width,height=int(width),int(height)
    if width<8 or height<12:raise ValueError("Die native Figur braucht ausreichend Platz für eine sichtbare Pose.")
    walk=_fit(_tiles(walk_data,4),4,width,height)
    talk=_fit(_tiles(talk_data,2),2,width,height)
    def fit_budget(color_budget):
        palette,indices=_palette(walk+talk,color_budget)
        frames=[];tracks={name:[] for name in STANDARD}
        for i,direction in enumerate(DIRECTIONS):
            idle,contact,passing,reverse=[f"{direction}{letter}" for letter in ("Idle","ContactA","Passing","ContactB")]
            quiet,speaking=f"{direction}Quiet",f"{direction}Speak"
            ids=(idle,contact,passing,reverse,quiet,speaking)
            images=indices[4*i:4*i+4]+indices[16+2*i:18+2*i]
            for identity,pixels in zip(ids,images):
                frames.append(CostumeFrame(identity,width,height,pixels,-width//2,1-height))
            motion=(contact,contact,passing,passing,reverse,reverse,passing,passing)
            commands={"init":(idle,),"walk":motion,"stand":(idle,),"talk_start":(speaking,quiet),
                      "talk_stop":(idle,),"gesture":(idle,)}
            for name,seq in commands.items():tracks[name].append(CostumeDirection(direction,seq,loop=name!="gesture"))
        costume=CostumeAsset(costume_name,palette,tuple(frames),tuple(CostumeAnimation(name,tuple(tracks[name]),slot) for name,slot in STANDARD.items()))
        candidate=canonical_json(replace(doc,costumes=(*doc.costumes,costume),ego_costume=costume_name) if create_new else
                                 replace(doc,costumes=tuple(costume if c.name==costume_name else c for c in doc.costumes)))
        native=parse_document(candidate)
        _align_costume_room_palettes(native)
        return candidate,frames,len({p for f in frames for p in f.pixels if p})
    for budget in range(31,0,-1):
        try:
            candidate,frames,colors=fit_budget(budget)
            break
        except ValueError as exc:
            if "Native room palette has no free COST color slots" not in str(exc):
                raise
    else:
        raise ValueError("Keine freien nativen Raumfarben für die Spielfigur.")
    out=Path(mkdtemp(prefix="studio-directional-hero-"))
    gallery=[]
    # Playback previews use the actual native-size palette/frames, not the
    # high-resolution source sheet. Both moving and speaking tracks visible.
    for direction in DIRECTIONS:
        for track in ("walk","talk_start"):
            path=out/f"{direction}-{track}.gif"
            render_costume_preview(candidate,costume_name,track,direction,140,path)
            gallery.append((str(path),f"{direction}: {track}"))
    ticket=(sha256(raw.encode()).hexdigest(),costume_name,sha256(walk_data).hexdigest(),
            sha256(talk_data).hexdigest(),width,height,create_new)
    return HeroReview(candidate,ticket,tuple(gallery),len(frames),colors)

def adopt_hero_sheet(raw,costume_name,walk_data,talk_data,width,height,ticket,*,create_new=False):
    review=prepare_hero_sheet(raw,costume_name,walk_data,talk_data,width,height,create_new=create_new)
    if ticket!=review.ticket:raise ValueError("Bitte die aktuellen Bildbögen erneut prüfen.")
    return review.project
