"""Standard original hero sprite sheets, jointly prepared and reviewed."""
from pathlib import Path
from .studio_hero_sheet import prepare_hero_sheet, adopt_hero_sheet
from .scumm_project import parse_document
from hashlib import sha256

def build_hero_sheet(gr):
    with gr.Accordion("Komplette Spielfigur aus Lauf- und Sprechbildbögen gestalten",open=False,elem_id="hero-sheet"):
        gr.Markdown("Wähle die vorhandene eigene Spielfigur. Zwei transparente PNG-Raster, jeweils vier Zeilen: Ost, West, Süd, Nord. "
                    "Laufbogen: vier Spalten (Stand, Schritt, Durchgang, Gegenschritt). Sprechbogen: zwei Spalten (neutral, sprechend). "
                    "Das Studio richtet die Füße aus, passt die Bilder auf die native Framegröße an und bereitet die bestmögliche COST-Palette vor, die mit den vorhandenen Raumfarben und Figuren tatsächlich exportierbar ist. "
                    "Die Standard-Lauf-, Stand- und Sprechfolgen bleiben native Animationen. Zusätzliche Gesten oder Ebenen werden nicht überschrieben.")
        load=gr.Button("Gewählte Spielfigur laden",elem_id="hero-sheet-load")
        context=gr.Textbox(label="Geladene Figur",interactive=False,elem_id="hero-sheet-context")
        walk=gr.File(label="Laufbildbogen (4 × 4 PNG)",type="filepath",file_types=[".png"],elem_id="hero-sheet-walk")
        talk=gr.File(label="Sprechbildbogen (2 × 4 PNG)",type="filepath",file_types=[".png"],elem_id="hero-sheet-talk")
        with gr.Row():
            width=gr.Number(label="Framebreite",precision=0,elem_id="hero-sheet-width")
            height=gr.Number(label="Framehöhe",precision=0,elem_id="hero-sheet-height")
        review=gr.Button("Native Figur und Bewegungen prüfen",elem_id="hero-sheet-review")
        summary=gr.Textbox(label="Prüfergebnis",interactive=False,elem_id="hero-sheet-summary")
        preview=gr.Gallery(label="Tatsächliche native Lauf- und Sprechfolgen",columns=4,interactive=False,elem_id="hero-sheet-preview")
        adopt=gr.Button("Geprüfte Spielfigur übernehmen",interactive=False,elem_id="hero-sheet-adopt")
        loaded,ticket=gr.State(None),gr.State(None)
    def bind(native,selected,report):
        def choose(raw,name):
            doc=parse_document(raw)
            c=next((c for c in doc.costumes if c.name==name and c.name==doc.ego_costume),None)
            if c is None:raise gr.Error("Bitte die aktuell eigene Spielfigur wählen.")
            return (name,sha256(raw.encode()).hexdigest()),name,c.frames[0].width,c.frames[0].height,None,None,None,"",[],gr.update(interactive=False)
        def plan(raw,name,bound,w,t,x,y):
            try:
                if bound!=(name,sha256(raw.encode()).hexdigest()):raise ValueError("Bitte die aktuelle Spielfigur erneut laden.")
                if not w or not t:raise ValueError("Bitte beide transparente Bildbögen auswählen.")
                r=prepare_hero_sheet(raw,name,Path(w).read_bytes(),Path(t).read_bytes(),x,y)
                return r.ticket,f"{r.count} Posen · vier Richtungen · {r.colors} deckende native Farben. Noch nicht übernommen.",list(r.gallery),gr.update(interactive=True)
            except (ValueError,OSError) as exc:return None,str(exc),[],gr.update(interactive=False)
        def apply(raw,name,bound,w,t,x,y,checked):
            try:
                if bound!=(name,sha256(raw.encode()).hexdigest()):raise ValueError("Bitte die aktuelle Spielfigur erneut laden.")
                result=adopt_hero_sheet(raw,name,Path(w).read_bytes(),Path(t).read_bytes(),x,y,checked)
            except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from exc
            return result,"Geprüfte Spielfigur übernommen.",None,"",None,"Spielfigur übernommen.",gr.update(interactive=False)
        load.click(choose,[native,selected],[loaded,context,width,height,walk,talk,ticket,summary,preview,adopt],concurrency_id="hero-sheet",concurrency_limit=1)
        review.click(plan,[native,selected,loaded,walk,talk,width,height],[ticket,summary,preview,adopt],concurrency_id="hero-sheet",concurrency_limit=1)
        adopt.click(apply,[native,selected,loaded,walk,talk,width,height,ticket],[native,report,loaded,context,ticket,summary,adopt],concurrency_id="hero-sheet",concurrency_limit=1)
    return bind
