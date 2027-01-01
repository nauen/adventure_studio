"""Normal review-and-adopt surface for complete original object states."""
from hashlib import sha256
from pathlib import Path
from .scumm_project import parse_document
from .studio_full_object_artwork import prepare_full_object_artwork, adopt_full_object_artwork


def build_full_object_artwork(gr):
    with gr.Accordion("Objektbildfläche und Zustände gemeinsam gestalten", open=False, elem_id="full-object-art"):
        gr.Markdown("Wähle oben den Raum und das Objekt. Eine gemeinsame Bildfläche bestimmt alle Zustände und das Klickziel. "
                    "X, Breite und Höhe müssen Vielfache von 8 Pixeln sein. SCUMM zeichnet die Objektbilder am horizontalen Streifenanfang. Die native Ankunft und die vorhandenen Anlaufpunkte "
                    "bleiben erhalten. Die Fläche und ihre Position werden von diesem nativen Objekteditor geführt und bleiben nach dem Story-Sync erhalten. Optional das Grundbild exakt aus der "
                    "vorhandenen Kulisse übernehmen; weitere Original-PNGs in IM01-, IM02-…-Reihenfolge wählen. "
                    "Transparente Bildteile übernehmen die vorhandene Kulisse, bei Inventargegenständen den nativen "
                    "transparenten Platz. Vorhandene Masken werden nicht abgeschnitten.")
        load=gr.Button("Gewähltes Objekt laden",elem_id="full-object-art-load")
        context=gr.Textbox(label="Geladenes Objekt",interactive=False,elem_id="full-object-art-context")
        with gr.Row():
            x=gr.Number(label="Fläche X",precision=0,elem_id="full-object-art-x")
            y=gr.Number(label="Fläche Y",precision=0,elem_id="full-object-art-y")
            width=gr.Number(label="Breite",precision=0,elem_id="full-object-art-width")
            height=gr.Number(label="Höhe",precision=0,elem_id="full-object-art-height")
        base=gr.Checkbox(label="IM01 exakt aus der Raumkulisse übernehmen",value=True,elem_id="full-object-art-base")
        files=gr.File(label="Weitere Bildzustände als geordnete PNG-Dateien",file_count="multiple",
                      file_types=[".png"],type="filepath",elem_id="full-object-art-files")
        review=gr.Button("Gemeinsame Bildfläche prüfen",elem_id="full-object-art-review")
        preview=gr.Gallery(label="Native Vorschau der Bildzustände",columns=2,object_fit="contain",
                           elem_id="full-object-art-preview")
        status=gr.Textbox(label="Bildflächen-Prüfbericht",interactive=False,elem_id="full-object-art-status")
        adopt=gr.Button("Geprüfte Bildfläche und Zustände übernehmen",interactive=False,elem_id="full-object-art-adopt")
        loaded,ticket=gr.State(None),gr.State(None)

    def bind(native,room,object_id,report):
        serial={"concurrency_id":"full-object-art", "concurrency_limit":1}
        def ctx(raw,room_name,identity):
            return room_name,identity,sha256(raw.encode()).hexdigest() if raw else None

        def choose(raw,room_name,identity):
            doc=parse_document(raw) if raw else None
            selected=next((r for r in doc.rooms if r.name==room_name),None) if doc else None
            old=next((h for h in selected.hotspots if h.id==identity),None) if selected else None
            if old is None or old.sprite_pixels is None:
                raise gr.Error("Bitte ein Objekt mit vorhandener Grafik wählen.")
            return (ctx(raw,room_name,identity),f"{room_name} / {identity}",old.x,old.y,old.width,old.height,
                    not old.pickup,None,[],f"{len(tuple(old.image_states()))} bestehende Bildzustände geladen.",None,
                    gr.update(interactive=False))

        load.click(choose,[native,room,object_id],[loaded,context,x,y,width,height,base,files,preview,status,ticket,adopt],**serial)
        def read(paths):
            return tuple(Path(path).read_bytes() for path in (paths or ()))

        def check(raw,room_name,identity,bound,left,top,w,h,use_base,paths):
            if bound!=ctx(raw,room_name,identity):
                return [],"Bitte das gewählte Objekt erneut laden.",None,gr.update(interactive=False)
            try:
                result=prepare_full_object_artwork(raw,room_name,identity,left,top,w,h,use_base,read(paths))
                return list(result.previews),f"{result.states} Bildzustände auf gemeinsamer Fläche geprüft. Noch nicht übernommen.",result.ticket,gr.update(interactive=True)
            except (ValueError,OSError) as exc:
                return [],str(exc),None,gr.update(interactive=False)

        inputs=[native,room,object_id,loaded,x,y,width,height,base,files]
        review.click(check,inputs,[preview,status,ticket,adopt],**serial)
        def save(raw,room_name,identity,bound,left,top,w,h,use_base,paths,checked):
            if bound!=ctx(raw,room_name,identity):
                raise gr.Error("Bitte das gewählte Objekt erneut laden.")
            try:
                updated=adopt_full_object_artwork(raw,room_name,identity,left,top,w,h,use_base,read(paths),checked)
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return updated,"Bildfläche und Zustände übernommen.",ctx(updated,room_name,identity),None,gr.update(interactive=False),"Bildfläche und Zustände übernommen."
        adopt.click(save,[*inputs,ticket],[native,status,loaded,ticket,adopt,report],**serial)
    return bind
