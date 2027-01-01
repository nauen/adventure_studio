"""Review and copy a named editable costume from an own Studio project."""
from dataclasses import dataclass, replace
from hashlib import sha256
from PIL import Image

from .scumm_project import parse_document, canonical_json
from .studio_project import parse_studio_project
from .studio_actors import render_costume_frame, set_actor_costume, actor_summary


@dataclass(frozen=True)
class EditableCostumeCopy:
    project: str
    summary: str
    image: Image.Image
    ticket: tuple


def _source(source):
    if not isinstance(source,str) or not source.strip():
        raise ValueError("Bitte eine eigene editierbare Studio-Projektdatei wählen.")
    _,raw=parse_studio_project(source)
    return parse_document(raw)


def editable_costume_choices(source):
    return [(f"{c.name} · {len(c.frames)} Bilder · {len(c.animations)} Animationen",c.name)
            for c in _source(source).costumes]


def prepare_editable_costume_copy(target,source,source_name,target_name,actor_id=None):
    if not target:
        raise ValueError("Bitte zuerst ein Zielprojekt öffnen.")
    incoming=_source(source);document=parse_document(target)
    costume=next((c for c in incoming.costumes if c.name==source_name),None)
    if costume is None:
        raise ValueError("Bitte ein benanntes Kostüm im Quellprojekt wählen.")
    name=(target_name or "").strip()
    if not name or any(c.name.casefold()==name.casefold() for c in document.costumes):
        raise ValueError("Bitte einen neuen, noch nicht verwendeten Kostümnamen wählen.")
    # Source costume only: no scenes, actors, voices, project-specific
    # sound assignments or Story are imported from the other project.
    copy=replace(costume,name=name,export_palette_slots=None)
    candidate=canonical_json(replace(document,costumes=(*document.costumes,copy)))
    selected=next((a for a in document.actors if a.id==actor_id),None)
    if actor_id is not None:
        if selected is None:raise ValueError("Bitte eine vorhandene Zielfigur wählen.")
        candidate=set_actor_costume(candidate,actor_id,name)
    parse_document(candidate)
    stand=next((a for a in copy.animations if a.name=="stand"),None)
    facing=next((d for d in stand.directions if d.direction=="S"),None) if stand else None
    ids={f.id for f in copy.frames}
    frame=next((cmd for cmd in facing.commands if cmd in ids),copy.frames[0].id) if facing else copy.frames[0].id
    image=render_costume_frame(candidate,name,frame)
    details=[f"{costume.name} → {name}: {len(copy.frames)} editierbare Bilder, {len(copy.animations)} benannte Animationen.",
             "Animationen: "+", ".join(a.name for a in copy.animations)+".",
             "Bilder, Anker, Ebenen, Palettenfarben und Animationsspuren werden unverändert kopiert."]
    if selected:
        details.append(f"Zielfigur {selected.id}: {selected.costume} → {name}. Position, Blickrichtung und Dialogbindung bleiben erhalten.")
    else:details.append("Nur Kopie anlegen; keine bestehende Figur wird umgestellt.")
    details.append("Andere Räume, Figuren, Story und Töne werden nicht übernommen. Raumfarben und ggf. Aktor-Tonmarken bleiben eine Einstellung des Zielprojekts.")
    ticket=(sha256(target.encode()).hexdigest(),sha256(source.encode()).hexdigest(),source_name,name,actor_id)
    return EditableCostumeCopy(candidate,"\n".join(details),image,ticket)


def adopt_editable_costume_copy(target,source,source_name,target_name,actor_id,ticket):
    review=prepare_editable_costume_copy(target,source,source_name,target_name,actor_id)
    if review.ticket!=ticket:
        raise ValueError("Bitte die aktuelle Quelle, Zielfigur und das Zielprojekt erneut prüfen.")
    return review.project
