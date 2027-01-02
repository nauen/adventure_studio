"""Standard original hero sprite sheets, jointly prepared and reviewed."""
from pathlib import Path
from io import BytesIO
from PIL import Image
from .studio_hero_sheet import prepare_hero_sheet, adopt_hero_sheet
from .studio_figure_image_request import figure_image_request
from .studio_image_generation import generated_draft, check_generated_origin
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
        with gr.Accordion("KI-Figurenauftrag: konsistente Lauf-, Sprech- und Gestenbögen",open=False,elem_id="hero-image-brief"):
            gr.Markdown("Ergänze die ausgewählte Rolle um die gewünschte Gestaltung. Ein Bildauftrag erzeugt einen ungeprüften transparenten Laufbogen und ersetzt den bisherigen nicht übernommenen Sprechentwurf. Für den passenden Sprech- und Gestenbogen wird nur der ausdrücklich ausgewählte und angezeigte Laufbogen als Identitätsreferenz gesendet. Pro bestätigtem Klick eine Ausgabe an den konfigurierten OpenAI-Bildanbieter; API-Kosten können entstehen. Beide Original-PNGs können weiterhin manuell importiert werden. Erst die native Figurenprüfung und Übernahme ändern das Kostüm.")
            design=gr.Textbox(label="Gestaltungsbeschreibung der Figur",lines=3,elem_id="hero-image-design")
            prepare=gr.Button("Bildaufträge für gewählte Figur erstellen",elem_id="hero-image-prepare")
            walk_brief=gr.Textbox(label="Laufbildauftrag",lines=8,interactive=False,elem_id="hero-image-walk-brief")
            walk_consent=gr.Checkbox(label="Diesen Laufbildauftrag an OpenAI senden; mögliche API-Kosten",value=False,elem_id="hero-image-walk-confirm")
            make_walk=gr.Button("Laufbogen erzeugen (Entwurf)",elem_id="hero-image-walk-generate")
            reference_load=gr.Button("Gewählten Laufbogen als Sprechreferenz anzeigen",elem_id="hero-image-reference-load")
            reference_preview=gr.Image(label="Tatsächlich gesendete Laufreferenz",interactive=False,height=220,elem_id="hero-image-reference")
            speech_brief=gr.Textbox(label="Sprech-/Gestenbildauftrag",lines=8,interactive=False,elem_id="hero-image-speech-brief")
            speech_consent=gr.Checkbox(label="Diesen Sprechbildauftrag und angezeigte Laufreferenz an OpenAI senden; mögliche API-Kosten",value=False,elem_id="hero-image-speech-confirm")
            make_speech=gr.Button("Sprech- und Gestenbogen erzeugen (Entwurf)",elem_id="hero-image-speech-generate")
            walk_origin=gr.Textbox(label="Herkunft des erzeugten Laufbogens",interactive=False,elem_id="hero-image-walk-origin")
            speech_origin=gr.Textbox(label="Herkunft des erzeugten Sprechbogens",interactive=False,elem_id="hero-image-speech-origin")
            manual=gr.Button("Herkunft eines manuell gewechselten Bogens zurücksetzen",elem_id="hero-image-manual")
            generated_status=gr.Textbox(label="Bilderzeugung",interactive=False,elem_id="hero-image-status")
            reference_sha=gr.State(None)
        review=gr.Button("Native Figur und Bewegungen prüfen",elem_id="hero-sheet-review")
        summary=gr.Textbox(label="Prüfergebnis",interactive=False,elem_id="hero-sheet-summary")
        preview=gr.Gallery(label="Tatsächliche native Lauf- und Sprechfolgen",columns=4,interactive=False,elem_id="hero-sheet-preview")
        adopt=gr.Button("Geprüfte Figur übernehmen",interactive=False,elem_id="hero-sheet-adopt")
        loaded,ticket=gr.State(None),gr.State(None)
    def bind(native,selected,report,story,linked):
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
            return ((name,sha256(raw.encode()).hexdigest(),create,actor),context,w,h,None,None,None,"",[],gr.update(interactive=False),
                    "", "", "", None, None, False, False, "", "", "")
        def source_sheets(w,t,walk_receipt,speech_receipt):
            sources=[]
            for kind,path,receipt in (("walk",w,walk_receipt),("speech",t,speech_receipt)):
                if receipt:
                    check_generated_origin(receipt,(Path(path).read_bytes(),))
                    sources.append((kind,receipt))
            return tuple(sources)

        def requests(raw,name,create,identity,target,bound,x,y,signal,story_raw,is_linked,note):
            chosen=identity if create else name
            actor=actor_id(raw,create,target)
            if bound!=(chosen,sha256(raw.encode()).hexdigest(),create,actor):
                raise ValueError("Bitte das aktuelle Figurenkostüm erneut laden.")
            selected_story=story_raw if is_linked else None
            return tuple(figure_image_request(selected_story,raw,chosen,actor,create,x,y,signal,note,stage)
                         for stage in ("walk","speech"))

        def prepare_requests(*args):
            try:return requests(*args)
            except ValueError as exc:raise gr.Error(str(exc)) from exc

        def reference_image(data):
            from io import BytesIO
            with Image.open(BytesIO(data),formats=["PNG"]) as im:
                return im.convert("RGBA")

        def generate_walk(raw,name,create,identity,target,bound,x,y,signal,story_raw,is_linked,note,shown,consent):
            try:
                current=requests(raw,name,create,identity,target,bound,x,y,signal,story_raw,is_linked,note)[0]
                path,origin=generated_draft(shown,current,consent,transparent=True,size="1024x1536")
                data=Path(path).read_bytes()
                return (path,origin,reference_image(data),sha256(data).hexdigest(),False,None,"",False,
                        "Laufbogen erzeugt. Vorherigen Sprechentwurf ersetzt; bitte Sprechbogen ergänzen und native Posen prüfen.",None,[],gr.update(interactive=False))
            except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from exc

        def load_reference(path):
            if not path:raise gr.Error("Bitte einen Laufbogen auswählen.")
            try:
                data=Path(path).read_bytes()
                return reference_image(data),sha256(data).hexdigest()
            except (ValueError,OSError) as exc:raise gr.Error("Laufbogen nicht lesbar.") from exc

        def generate_speech(raw,name,create,identity,target,bound,x,y,signal,story_raw,is_linked,note,shown,consent,path,receipt,ref_hash):
            try:
                current=requests(raw,name,create,identity,target,bound,x,y,signal,story_raw,is_linked,note)[1]
                if not path:raise ValueError("Bitte zuerst den Laufbogen erzeugen oder auswählen.")
                data=Path(path).read_bytes()
                if sha256(data).hexdigest()!=ref_hash:
                    raise ValueError("Bitte den aktuellen Laufbogen zuerst als Sprechreferenz anzeigen.")
                if receipt:check_generated_origin(receipt,(data,))
                generated,origin=generated_draft(shown,current,consent,transparent=True,size="1024x1536",reference=data)
                return (generated,origin,False,"Beide Bildbögen bereit. Bitte native Figur und Bewegungen prüfen.",None,[],gr.update(interactive=False))
            except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from exc

        def plan(raw,name,create,identity,target,bound,w,t,x,y,signal,walk_receipt,speech_receipt):
            name=identity if create else name
            try:
                actor=actor_id(raw,create,target)
                if bound!=(name,sha256(raw.encode()).hexdigest(),create,actor):raise ValueError("Bitte das aktuelle Figurenkostüm erneut laden.")
                if not w or not t:raise ValueError("Bitte beide transparente Bildbögen auswählen.")
                r=prepare_hero_sheet(raw,name,Path(w).read_bytes(),Path(t).read_bytes(),x,y,create_new=create,gesture_column=signal,actor_id=actor,source_sheets=source_sheets(w,t,walk_receipt,speech_receipt))
                return r.ticket,f"{r.count} Posen · vier Richtungen · {r.colors} deckende native Farben. Noch nicht übernommen.",list(r.gallery),gr.update(interactive=True)
            except (ValueError,OSError) as exc:return None,str(exc),[],gr.update(interactive=False)
        def apply(raw,name,create,identity,target,bound,w,t,x,y,signal,walk_receipt,speech_receipt,checked):
            name=identity if create else name
            try:
                actor=actor_id(raw,create,target)
                if bound!=(name,sha256(raw.encode()).hexdigest(),create,actor):raise ValueError("Bitte das aktuelle Figurenkostüm erneut laden.")
                result=adopt_hero_sheet(raw,name,Path(w).read_bytes(),Path(t).read_bytes(),x,y,checked,create_new=create,gesture_column=signal,actor_id=actor,source_sheets=source_sheets(w,t,walk_receipt,speech_receipt))
            except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from exc
            selection=gr.update(choices=[c.name for c in parse_document(result).costumes],value=name) if create else gr.skip()
            primary=parse_document(result).ego_costume==name
            label="Spielfigur" if primary else "Nebenfigur"
            return result,f"Geprüfte {label} übernommen.",None,"",None,f"{label} übernommen.",gr.update(interactive=False),selection
        inputs=[native,selected,new,new_name,new_target]
        serial={"concurrency_id":"hero-sheet","concurrency_limit":1}
        load.click(choose,inputs,[loaded,context,width,height,walk,talk,ticket,summary,preview,adopt,
                                 design,walk_brief,speech_brief,reference_preview,reference_sha,
                                 walk_consent,speech_consent,walk_origin,speech_origin,generated_status],**serial)
        request_inputs=[*inputs,loaded,width,height,gesture,story,linked,design]
        prepare.click(prepare_requests,request_inputs,[walk_brief,speech_brief],**serial)
        make_walk.click(generate_walk,[*request_inputs,walk_brief,walk_consent],
                        [walk,walk_origin,reference_preview,reference_sha,walk_consent,talk,speech_origin,speech_consent,generated_status,ticket,preview,adopt],**serial)
        reference_load.click(load_reference,[walk],[reference_preview,reference_sha],**serial)
        make_speech.click(generate_speech,[*request_inputs,speech_brief,speech_consent,walk,walk_origin,reference_sha],
                          [talk,speech_origin,speech_consent,generated_status,ticket,preview,adopt],**serial)
        manual.click(lambda:("","",None,[],gr.update(interactive=False)),None,
                     [walk_origin,speech_origin,ticket,preview,adopt],**serial)
        review.click(plan,[*inputs,loaded,walk,talk,width,height,gesture,walk_origin,speech_origin],[ticket,summary,preview,adopt],**serial)
        adopt.click(apply,[*inputs,loaded,walk,talk,width,height,gesture,walk_origin,speech_origin,ticket],[native,report,loaded,context,ticket,summary,adopt,selected],**serial)
    return bind
