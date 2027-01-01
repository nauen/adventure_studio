"""Review a new standing NPC's two-pose performance in the ordinary Figureneditor."""
from hashlib import sha256
from pathlib import Path
from .scumm_project import parse_document
from .studio_standing_npc import prepare_standing_npc, adopt_standing_npc


def build_standing_npc(gr):
    with gr.Accordion("Stehende Nebenfigur aus Stand- und Sprechpose gestalten",open=False,elem_id="standing-npc"):
        gr.Markdown("Wähle ein bisher einbildiges NPC-Kostüm. Der Originalbogen hat zwei Spalten (Stand, Sprechen) und eine oder mehrere Figurenzeilen. "
                    "Das Studio übernimmt die ausgewählte Zeile in die vorhandene native Bildgröße und bereitet eine exportierbare Figurenpalette vor. "
                    "West und Ost werden gespiegelt; Nord und Süd erhalten vorerst die Standansicht. Die Figur bleibt an ihrem Ort, die vorhandenen Dialogbindungen bleiben erhalten.")
        load=gr.Button("Gewähltes NPC-Kostüm laden",elem_id="standing-npc-load")
        context=gr.Textbox(label="Geladenes Kostüm",interactive=False,elem_id="standing-npc-context")
        source=gr.File(label="Originalbogen (PNG, transparent)",type="filepath",file_types=[".png"],elem_id="standing-npc-source")
        with gr.Row():
            rows=gr.Number(label="Zeilenanzahl",value=4,precision=0,elem_id="standing-npc-rows")
            row=gr.Number(label="Figurenzeile",value=1,precision=0,elem_id="standing-npc-row")
            mirror=gr.Checkbox(label="Original blickt nach rechts (nach West spiegeln)",value=False,elem_id="standing-npc-mirror")
        review=gr.Button("Stand- und Sprechbewegung prüfen",elem_id="standing-npc-review")
        summary=gr.Textbox(label="Prüfergebnis",interactive=False,elem_id="standing-npc-summary")
        preview=gr.Gallery(label="Tatsächliche native Posen und Bewegungen",columns=4,interactive=False,elem_id="standing-npc-preview")
        adopt=gr.Button("Geprüfte Nebenfigur übernehmen",interactive=False,elem_id="standing-npc-adopt")
        loaded,ticket=gr.State(None),gr.State(None)

    def bind(native,selected,report):
        def choose(raw,name):
            doc=parse_document(raw)
            c=next((c for c in doc.costumes if c.name==name and c.name!=doc.ego_costume),None)
            if c is None:raise gr.Error("Bitte eine Nebenfigur auswählen.")
            return (name,sha256(raw.encode()).hexdigest()),name,None,"",[],None,gr.update(interactive=False)
        def plan(raw,name,bound,path,index,total,flip):
            try:
                if bound!=(name,sha256(raw.encode()).hexdigest()):raise ValueError("Bitte das gewählte Kostüm erneut laden.")
                if not path:raise ValueError("Bitte Originalbogen wählen.")
                r=prepare_standing_npc(raw,name,Path(path).read_bytes(),index,total,flip)
                return r.ticket,f"Vier native Posen · {r.colors} deckende Farben. Noch nicht übernommen.",list(r.gallery),gr.update(interactive=True)
            except (ValueError,OSError) as exc:return None,str(exc),[],gr.update(interactive=False)
        def apply(raw,name,bound,path,index,total,flip,checked):
            try:
                if bound!=(name,sha256(raw.encode()).hexdigest()):raise ValueError("Bitte das gewählte Kostüm erneut laden.")
                result=adopt_standing_npc(raw,name,Path(path).read_bytes(),index,total,flip,checked)
            except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from exc
            return result,"Geprüfte Nebenfigur übernommen.",None,"",None,"Nebenfigur übernommen.",gr.update(interactive=False)
        serial=dict(concurrency_id="standing-npc",concurrency_limit=1)
        load.click(choose,[native,selected],[loaded,context,source,summary,preview,ticket,adopt],**serial)
        inputs=[native,selected,loaded,source,row,rows,mirror]
        review.click(plan,inputs,[ticket,summary,preview,adopt],**serial)
        adopt.click(apply,[*inputs,ticket],[native,report,loaded,context,ticket,summary,adopt],**serial)
    return bind
