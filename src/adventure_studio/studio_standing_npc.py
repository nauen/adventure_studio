"""Turn a static NPC into a painted, talking character from an original pair."""
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO

from PIL import Image

from .scumm_costume import CostumeDirection
from .scumm_project import canonical_json, parse_document
from .studio_costume_skin import prepare_costume_skin

STANDARD={"stand":12,"talk_start":16,"talk_stop":20,"gesture":24}

@dataclass(frozen=True)
class StandingNpcReview:
    project:str
    ticket:tuple
    gallery:tuple
    colors:int


def prepare_standing_npc(raw,name,sheet_data,row,rows,mirror):
    doc=parse_document(raw)
    old=next((c for c in doc.costumes if c.name==name),None)
    if old is None or old.name==doc.ego_costume or not any(a.costume==name for a in doc.actors):
        raise ValueError("Bitte eine vorhandene Nebenfigur mit eigenem Kostüm auswählen.")
    if (len(old.frames)!=1 or {a.name:a.index for a in old.animations}!=STANDARD
            or old.layer_order!=("body",) or any(t.layers for a in old.animations for t in a.directions)):
        raise ValueError("Nur bisher einbildige Standfiguren gestalten; vorhandene Regie nicht überschreiben.")
    if any(type(n) not in (int,float) or int(n)!=n for n in (row,rows)) or not 1<=row<=rows<=16:
        raise ValueError("Bitte die tatsächliche Figurenzeile und Zeilenzahl wählen.")
    row,rows=int(row),int(rows)
    with Image.open(BytesIO(sheet_data),formats=["PNG"]) as source:
        if source.mode!="RGBA" and "transparency" not in source.info:
            raise ValueError("Bitte transparenten Figurenbogen wählen.")
        im=source.convert("RGBA")
        pair=im.crop((0,round((row-1)*im.height/rows),im.width,round(row*im.height/rows)))
    source_pair=BytesIO();pair.save(source_pair,format="PNG")
    # Keep the pre-existing stable stand frame identity. New poses are
    # staged only inside the reviewed result; the old project is untouched.
    idle=old.frames[0];ids=(idle.id,"WestSpeak","EastIdle","EastSpeak")
    if len(set(ids))!=4:raise ValueError("Die vorhandene Bild-ID kollidiert mit den neuen Posen.")
    tracks=[]
    for a in old.animations:
        dirs=[]
        for direction in ("N","E","S","W"):
            quiet,talking=(ids[2],ids[3]) if direction=="E" else (ids[0],ids[1])
            commands=(talking,quiet) if a.name=="talk_start" else (talking,) if a.name=="gesture" else (quiet,)
            dirs.append(CostumeDirection(direction,commands,loop=a.name!="gesture"))
        tracks.append(replace(a,directions=tuple(dirs)))
    costume=replace(old,frames=tuple(replace(idle,id=i) for i in ids),animations=tuple(tracks),mirror_west=False)
    draft=canonical_json(replace(doc,costumes=tuple(costume if c.name==name else c for c in doc.costumes)))
    mappings=[[ids[0],"Stand/Sprechen",1,mirror],[ids[1],"Stand/Sprechen",2,mirror],
              [ids[2],"Stand/Sprechen",1,not mirror],[ids[3],"Stand/Sprechen",2,not mirror]]
    review=prepare_costume_skin(draft,name,source_pair.getvalue(),None,mappings,stand_rows=1)
    ticket=(sha256(raw.encode()).hexdigest(),name,sha256(sheet_data).hexdigest(),row,rows,mirror)
    return StandingNpcReview(review.project,ticket,review.gallery,review.colors)


def adopt_standing_npc(raw,name,sheet_data,row,rows,mirror,ticket):
    review=prepare_standing_npc(raw,name,sheet_data,row,rows,mirror)
    if review.ticket!=ticket:
        raise ValueError("Bitte Figur, Zeile und Originalbildbogen erneut prüfen.")
    return review.project
