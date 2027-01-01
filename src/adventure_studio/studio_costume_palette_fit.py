"""Explicit, reviewed fit of one costume to the actual native room palette."""
from dataclasses import dataclass, replace
from hashlib import sha256
from PIL import Image, ImageDraw

from .scumm_project import parse_document, canonical_json
from .scumm_costume_room_palette import pack_local_costumes


@dataclass(frozen=True)
class CostumePaletteFit:
    project: str
    changes: tuple
    image: Image.Image
    summary: str
    ticket: tuple


def _pose(costume, frame):
    image=Image.frombytes("RGBA",(frame.width,frame.height),bytes(
        channel for i in frame.pixels for channel in
        ((*costume.palette[costume.palette_first+i],255) if i else (0,0,0,0))))
    scale=min(8,192/max(frame.width,frame.height))
    return image.resize((max(1,round(frame.width*scale)),max(1,round(frame.height*scale))),
                        Image.Resampling.NEAREST)


def prepare_costume_palette_fit(raw,name):
    doc=parse_document(raw)
    costume=next((c for c in doc.costumes if c.name==name),None)
    if costume is None:
        raise ValueError("Bitte vorhandene Costume wählen.")
    _,packed=pack_local_costumes(doc,fit_costume=name)
    fitted=next(c for c in packed if c.name==name)
    changes=tuple((i,old,new) for i,(old,new) in enumerate(zip(costume.palette,fitted.palette))
                  if old!=new)
    # Store only explicitly reviewed local colors, never the temporary
    # export palette indices or any rewritten room data.
    updated=replace(costume,palette=fitted.palette)
    candidate=replace(doc,costumes=tuple(updated if c.name==name else c for c in doc.costumes))
    # The regular exact exporter must succeed without approximation after
    # adoption; no relaxed export contract is introduced.
    pack_local_costumes(candidate)
    changed={i-costume.palette_first for i,_,_ in changes}
    frame=max(costume.frames,key=lambda f:sum(i in changed for i in f.pixels))
    before,after=_pose(costume,frame),_pose(updated,frame)
    canvas=Image.new("RGB",(432,224),(36,40,48))
    for k,image in enumerate((before,after)):
        canvas.paste(image,(k*216+(216-image.width)//2,(208-image.height)//2),image)
    draw=ImageDraw.Draw(canvas)
    draw.text((8,208),"Original", fill=(250,250,250))
    draw.text((224,208),"Geprüfte Anpassung",fill=(250,250,250))
    label="Farbplatz" if len(changes)==1 else "Farbplätze"
    lines=[f"{name}: {len(changes)} {label} angepasst. Alle Frames, Animationen, Actor-Zuordnungen und Raumgrafiken bleiben unverändert."]
    for idx,old,new in changes:lines.append(f"Farbe {idx-costume.palette_first}: RGB {old} → {new}")
    if not changes:lines.append("Kostüm passt bereits exakt. Keine Änderung erforderlich.")
    return CostumePaletteFit(canonical_json(candidate),changes,canvas,"\n".join(lines),
                             (sha256(raw.encode()).hexdigest(),name,changes))


def adopt_costume_palette_fit(raw,name,ticket):
    review=prepare_costume_palette_fit(raw,name)
    if ticket!=review.ticket:
        raise ValueError("Bitte aktuelle Costume und Projektfarben erneut prüfen.")
    if not review.changes:
        raise ValueError("Kostüm passt bereits exakt; nichts zu übernehmen.")
    return review.project
