"""Repaint existing native costume frames, keeping their named acting."""
from pathlib import Path
from hashlib import sha256
from PIL import Image,ImageDraw

from .scumm_project import parse_document
from .studio_costume_skin import skin_assignments,prepare_costume_skin,adopt_costume_skin,_separate_poses
from .studio_hero_sheet import _fit


def format_skin_mapping(rows):
    return "\n".join(f"{frame}; {sheet}; {cell}; {'Ja' if flip else 'Nein'}" for frame,sheet,cell,flip in rows)

def parse_skin_mapping(value):
    rows=[]
    for line in (value or "").splitlines():
        if not line.strip():continue
        parts=[p.strip() for p in line.split(";")]
        if len(parts)!=4 or not parts[2].isdigit() or parts[3].casefold() not in ("ja","nein"):
            raise ValueError("Je Zeile: Frame-ID; Bildbogen; Zellnummer; Spiegeln Ja oder Nein.")
        rows.append([parts[0],parts[1],int(parts[2]),parts[3].casefold()=="ja"])
    return rows

def preview_sheet(data,columns,width,height):
    poses=_fit(_separate_poses(data,columns),columns,width,height)
    scale=3;w=width*scale+12;h=height*scale+26
    preview=Image.new("RGB",(w*columns,h*4),(35,40,47))
    draw=ImageDraw.Draw(preview)
    for i,pose in enumerate(poses):
        x=(i%columns)*w;y=(i//columns)*h
        fitted=pose.resize((width*scale,height*scale),Image.Resampling.NEAREST)
        preview.paste(fitted,(x+6,y+5),fitted)
        draw.text((x+8,y+height*scale+6),str(i+1),fill=(255,226,166))
    return preview

def build_costume_skin(gr):
    with gr.Accordion("Vorhandene Figur neu bebildern – Animationsabläufe erhalten",open=False,elem_id="costume-skin"):
        gr.Markdown("Wähle die vorhandene Figur und lade die Originalbildbögen. Vier Zeilen mit zwei Stand-/Sprechposen und vier Zeilen mit vier Gesten. "
                    "Die Vorschau nummeriert die tatsächlichen Posen. Für jedes vorhandene native Bild die passende Nummer zuordnen; "
                    "mit Ja kann eine Pose gespiegelt werden. Regie, Bildanker, Animationsfolgen und Dialogzuordnungen bleiben erhalten. "
                    "Der Farbfit nutzt nach Möglichkeit bereits vorhandene stabile Raumfarben, ohne Kulissen umzufärben.")
        load=gr.Button("Vorhandene Figur und Bild-IDs laden",elem_id="costume-skin-load")
        context=gr.Textbox(label="Geladene Figur",interactive=False,elem_id="costume-skin-context")
        stand=gr.File(label="Stand-/Sprechbildbogen (2 × 4)",type="filepath",file_types=[".png"],elem_id="costume-skin-stand")
        gestures=gr.File(label="Gestenbildbogen (4 × 4)",type="filepath",file_types=[".png"],elem_id="costume-skin-gestures")
        with gr.Row():
            stand_preview=gr.Image(label="Stand/Sprechen: nummerierte Posen",interactive=False,elem_id="costume-skin-stand-preview")
            gesture_preview=gr.Image(label="Gesten: nummerierte Posen",interactive=False,elem_id="costume-skin-gesture-preview")
        mapping=gr.Textbox(label="Bildzuordnung (Frame-ID; Bildbogen; Zellnummer; Spiegeln Ja/Nein)",lines=12,elem_id="costume-skin-mapping")
        review=gr.Button("Figur mit bestehenden Bewegungen prüfen",elem_id="costume-skin-review")
        summary=gr.Textbox(label="Prüfergebnis",interactive=False,elem_id="costume-skin-summary")
        gallery=gr.Gallery(label="Vorhandene Animationsfolgen mit den neuen Posen",columns=4,interactive=False,elem_id="costume-skin-preview")
        adopt=gr.Button("Geprüfte Figur übernehmen",interactive=False,elem_id="costume-skin-adopt")
        loaded,ticket=gr.State(None),gr.State(None)
    def bind(native,selected,report):
        def choose(raw,name):
            rows=skin_assignments(raw,name)
            return (name,sha256(raw.encode()).hexdigest()),name,format_skin_mapping(rows),None,None,None,None,None,"",[],gr.update(interactive=False)
        def previews(raw,name,bound,s,g):
            if not raw or bound!=(name,sha256(raw.encode()).hexdigest()):return None,None
            costume=next(c for c in parse_document(raw).costumes if c.name==name)
            w,h=costume.frames[0].width,costume.frames[0].height
            try:return preview_sheet(Path(s).read_bytes(),2,w,h) if s else None,preview_sheet(Path(g).read_bytes(),4,w,h) if g else None
            except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from exc
        def plan(raw,name,bound,s,g,rows):
            try:
                if bound!=(name,sha256(raw.encode()).hexdigest()):raise ValueError("Bitte die aktuelle Figur erneut laden.")
                if not s or not g:raise ValueError("Bitte beide Bildbögen auswählen.")
                r=prepare_costume_skin(raw,name,Path(s).read_bytes(),Path(g).read_bytes(),parse_skin_mapping(rows))
                return r.ticket,f"{r.count} Posen · {r.colors} deckende native Farben, davon {r.reused} bereits vorhandene Farben. Animationsabläufe unverändert. Noch nicht übernommen.",list(r.gallery),gr.update(interactive=True)
            except (ValueError,OSError) as exc:return None,str(exc),[],gr.update(interactive=False)
        def apply(raw,name,bound,s,g,rows,checked):
            try:
                if bound!=(name,sha256(raw.encode()).hexdigest()):raise ValueError("Bitte die aktuelle Figur erneut laden.")
                result=adopt_costume_skin(raw,name,Path(s).read_bytes(),Path(g).read_bytes(),parse_skin_mapping(rows),checked)
            except (ValueError,OSError) as exc:raise gr.Error(str(exc)) from exc
            return result,"Geprüfte Figur übernommen; vorhandene Animationsabläufe unverändert.",None,"",None,"Figur übernommen.",gr.update(interactive=False)
        load.click(choose,[native,selected],[loaded,context,mapping,stand,gestures,stand_preview,gesture_preview,ticket,summary,gallery,adopt],concurrency_id="costume-skin",concurrency_limit=1)
        gr.on([stand.change,gestures.change],previews,[native,selected,loaded,stand,gestures],[stand_preview,gesture_preview],concurrency_id="costume-skin",concurrency_limit=1)
        review.click(plan,[native,selected,loaded,stand,gestures,mapping],[ticket,summary,gallery,adopt],concurrency_id="costume-skin",concurrency_limit=1)
        adopt.click(apply,[native,selected,loaded,stand,gestures,mapping,ticket],[native,report,loaded,context,ticket,summary,adopt],concurrency_id="costume-skin",concurrency_limit=1)
    return bind
