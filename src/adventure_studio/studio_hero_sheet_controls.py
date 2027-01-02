"""Standard original hero sprite sheets, jointly prepared and reviewed."""
from pathlib import Path
from .studio_hero_sheet import prepare_hero_sheet, adopt_hero_sheet
from .scumm_project import parse_document
from hashlib import sha256
import re

def build_hero_sheet(gr):
    with gr.Accordion("Komplette Figur aus Lauf- und Sprechbildbögen gestalten",open=False,elem_id="hero-sheet"):
        gr.Markdown("Wähle die Spielfigur oder das Kostüm einer laufenden Nebenfigur, oder erstelle direkt aus beiden Bildbögen ein neues Kostüm für die Spielfigur oder einen gewählten Actor. "
                    "Zwei transparente PNG-Raster, jeweils vier Zeilen: Ost, West, Süd, Nord. "
                    "Laufbogen: vier Spalten (Stand, Schritt, Durchgang, Gegenschritt). Sprechbogen: zwei Spalten (neutral, sprechend), bei eigener Geste dritte Spalte Signalpose. "
                    "Das Studio richtet die Füße aus, passt die Bilder auf die native Framegröße an und bereitet die bestmögliche COST-Palette vor, die mit den vorhandenen Raumfarben und Figuren tatsächlich exportierbar ist. "
                    "Die Actor-Bindungen und Ego-Auswahl bleiben beim Bearbeiten eines Kostüms erhalten. Zusätzliche oder mehrschrittige Gesten und Ebenen werden nicht überschrieben.")
        new=gr.Checkbox(label="Neue Figur direkt aus den Bildbögen erstellen", value=False,elem_id="hero-sheet-new")
        new_name=gr.Textbox(label="Neue eindeutige Costume-ID",visible=False,elem_id="hero-sheet-new-name")
        new_target=gr.Dropdown(label="Neue Figur für",choices=[("Spielfigur (Ego)","__ego__")],value="__ego__",visible=False,elem_id="hero-sheet-new-target")
        load=gr.Button("Gewähltes Kostüm laden / neue Figur vorbereiten",elem_id="hero-sheet-load")
        context=gr.Textbox(label="Geladene Figur",interactive=False,elem_id="hero-sheet-context")
        walk=gr.File(label="Laufbildbogen (4 × 4 PNG)",type="filepath",file_types=[".png"],elem_id="hero-sheet-walk")
        talk=gr.File(label="Sprechbildbogen (2 × 4, mit Geste 3 × 4 PNG)",type="filepath",file_types=[".png"],elem_id="hero-sheet-talk")
        gesture=gr.Checkbox(label="Dritte Spalte: eigene Signalpose je Richtung",value=False,elem_id="hero-sheet-gesture")
        with gr.Row():
            width=gr.Number(label="Framebreite",precision=0,elem_id="hero-sheet-width")
            height=gr.Number(label="Framehöhe",precision=0,elem_id="hero-sheet-height")
        review=gr.Button("Native Figur und Bewegungen prüfen",elem_id="hero-sheet-review")
        summary=gr.Textbox(label="Prüfergebnis",interactive=False,elem_id="hero-sheet-summary")
        preview=gr.Gallery(label="Tatsächliche native Lauf- und Sprechfolgen",columns=4,interactive=False,elem_id="hero-sheet-preview")
        adopt=gr.Button("Geprüfte Figur übernehmen",interactive=False,elem_id="hero-sheet-adopt")
        loaded,ticket=gr.State(None),gr.State(None)
    def bind(native,selected,report):
        def show_new_target(create,raw):
            actors=parse_document(raw).actors if raw else ()
            choices=[("Spielfigur (Ego)","__ego__"),*((f"{a.display_name or a.id} ({a.room})",a.id) for a in actors)]
            return gr.update(visible=create),gr.update(choices=choices,value="__ego__",visible=create)
        new.input(show_new_target,[new,native],[new_name,new_target],show_progress="hidden")

        def actor_id(raw,create,target):
            if not create or target=="__ego__":return None
            if not any(a.id==target for a in parse_document(raw).actors):
                raise ValueError("Bitte die aktuelle Spielfigur oder Nebenfigur wählen.")
            return target

        def choose(raw,name,create,identity,target):
            doc=parse_document(raw)
            if create:
                if not identity or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",identity):
                    raise gr.Error("Bitte eine gültige neue Costume-ID eingeben.")
                if any(c.name.casefold()==identity.casefold() for c in doc.costumes):
                    raise gr.Error("Diese Costume-ID existiert bereits.")
                name=identity
                w,h=30,44
            else:
                c=next((c for c in doc.costumes if c.name==name and
                        (c.name==doc.ego_costume or any(a.costume==c.name for a in doc.actors))),None)
                if c is None:raise gr.Error("Bitte eine Spielfigur oder ein vorhandenes Actor-Kostüm wählen.")
                w,h=c.frames[0].width,c.frames[0].height
            try: actor=actor_id(raw,create,target)
            except ValueError as exc:raise gr.Error(str(exc)) from exc
            context=name if actor is None else f"{name} → {actor}"
            return (name,sha256(raw.encode()).hexdigest(),create,actor),context,w,h,None,None,None,"",[],gr.update(interactive=False)
        def plan(raw,name,create,identity,target,bound,w,t,x,y,signal):
            name=identity if create else name
            try:
                actor=actor_id(raw,create,target)
                if bound!=(name,sha256(raw.encode()).hexdigest(),create,actor):raise ValueError("Bitte das aktuelle Figurenkostüm erneut laden.")
                if not w or not t:raise ValueError("Bitte beide transparente Bildbögen auswählen.")
                r=prepare_hero_sheet(raw,name,Path(w).read_bytes(),Path(t).read_bytes(),x,y,create_new=create,gesture_column=signal,actor_id=actor)
                return r.ticket,f"{r.count} Posen · vier Richtungen · {r.colors} deckende native Farben. Noch nicht übernommen.",list(r.gallery),gr.update(interactive=True)
            except (ValueError,OSError) as exc:return None,str(exc),[],gr.update(interactive=False)
        def apply(raw,name,create,identity,target,bound,w,t,x,y,signal,checked):
            name=identity if create else name
            try:
                actor=actor_id(raw,create,target)
                if bound!=(name,sha256(raw.encode()).hexdigest(),create,actor):raise ValueError("Bitte das aktuelle Figurenkostüm erneut laden.")
                result=adopt_hero_sheet(raw,name,Path(w).read_bytes(),Path(t).read_bytes(),x,y,checked,create_new=create,gesture_column=signal,actor_id=actor)
            except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from exc
            selection=gr.update(choices=[c.name for c in parse_document(result).costumes],value=name) if create else gr.skip()
            primary=parse_document(result).ego_costume==name
            label="Spielfigur" if primary else "Nebenfigur"
            return result,f"Geprüfte {label} übernommen.",None,"",None,f"{label} übernommen.",gr.update(interactive=False),selection
        inputs=[native,selected,new,new_name,new_target]
        load.click(choose,inputs,[loaded,context,width,height,walk,talk,ticket,summary,preview,adopt],concurrency_id="hero-sheet",concurrency_limit=1)
        review.click(plan,[*inputs,loaded,walk,talk,width,height,gesture],[ticket,summary,preview,adopt],concurrency_id="hero-sheet",concurrency_limit=1)
        adopt.click(apply,[*inputs,loaded,walk,talk,width,height,gesture,ticket],[native,report,loaded,context,ticket,summary,adopt,selected],concurrency_id="hero-sheet",concurrency_limit=1)
    return bind
