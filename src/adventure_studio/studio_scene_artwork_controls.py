"""Reviewed original room composition and seamless static clickable objects."""
from pathlib import Path
from .studio_scene_artwork import room_art_objects, prepare_scene_artwork, adopt_scene_artwork
from .scumm_project import parse_document
from hashlib import sha256

def build_scene_artwork(gr):
    with gr.Accordion("Neuen Raum bebildern / Klickbereiche aus der Kulisse übernehmen", open=False, elem_id="scene-artwork"):
        gr.Markdown("Wähle oben den Raum und lade seine Klickbereiche. Ein deckendes Original-PNG darf beliebige Abmessungen haben: Der sichtbare Bereich wird vom Boden aus eingepasst und der neue Raum erhält die vorhandenen Projektfarben. Ein etwaiger automatischer Demo-Lauf entfällt, die gewählte Ankunft bleibt. Für vorhandene Gemälde nur die gewünschten statischen Klickbereiche übernehmen. Die Objektbilder stammen exakt aus der Kulisse; orange Rahmen erscheinen nur in der Vorschau.")
        load = gr.Button("Gewählten Raum laden", elem_id="scene-artwork-load")
        context_label = gr.Textbox(label="Geladener Raum", interactive=False, elem_id="scene-artwork-context")
        source = gr.File(label="Original-PNG für einen neuen Raum (optional)", file_types=[".png"], type="filepath", elem_id="scene-artwork-source")
        height = gr.Number(label="Höhe des sichtbaren Spielbilds", value=144, precision=0, elem_id="scene-artwork-height")
        inherit = gr.Checkbox(label="Bedienleisten-Farbvorlage des kompatiblen Raums übernehmen (neue Kulisse)", value=True, elem_id="scene-artwork-ui-colors")
        objects = gr.Dropdown(label="Klickobjekte aus bemaltem Hintergrund", multiselect=True, choices=[], elem_id="scene-artwork-objects")
        review = gr.Button("Kulisse und Klickbereiche prüfen", elem_id="scene-artwork-review")
        preview = gr.Image(format="png", interactive=False, label="Vorschau", elem_id="scene-artwork-preview")
        status = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="scene-artwork-status")
        adopt = gr.Button("Geprüfte Kulisse und Klickbilder übernehmen", interactive=False, elem_id="scene-artwork-adopt")
        loaded,ticket=gr.State(None),gr.State(None)
    def bind(native,room,report):
        serial={"concurrency_id":"scene-artwork", "concurrency_limit":1}
        def ctx(raw,selected):
            return selected,sha256(raw.encode()).hexdigest()
        def choose(raw,selected):
            if not raw or not any(r.name==selected for r in parse_document(raw).rooms):
                raise gr.Error("Bitte Raum wählen.")
            return ctx(raw,selected),selected,gr.update(choices=room_art_objects(raw,selected),value=[]),None,None,"",None,gr.update(interactive=False)
        load.click(choose,[native,room],[loaded,context_label,objects,source,preview,status,ticket,adopt],**serial)
        def check(raw,selected,bound,path,h,ids,copy_colors):
            if ctx(raw,selected)!=bound:
                return None,"Bitte gewählten Raum erneut laden.",None,gr.update(interactive=False)
            try:
                result=prepare_scene_artwork(raw,selected,Path(path).read_bytes() if path else None,h,ids,copy_colors)
                return result.image,f"Kulisse und {len(ids or [])} Klickbereiche geprüft. Noch nicht übernommen.",result.ticket,gr.update(interactive=True)
            except (ValueError,OSError) as exc:
                return None,str(exc),None,gr.update(interactive=False)
        review.click(check,[native,room,loaded,source,height,objects,inherit],[preview,status,ticket,adopt],**serial)
        def apply(raw,selected,bound,path,h,ids,copy_colors,checked):
            if ctx(raw,selected)!=bound:
                raise gr.Error("Bitte gewählten Raum erneut laden.")
            try:
                updated=adopt_scene_artwork(raw,selected,Path(path).read_bytes() if path else None,h,ids,checked,copy_colors)
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return updated,"Kulisse und Klickbilder übernommen.",None,"",None,[],None,"Bilder übernommen.",gr.update(interactive=False),None
        adopt.click(apply,[native,room,loaded,source,height,objects,inherit,ticket],
                    [native,report,loaded,context_label,source,objects,preview,status,adopt,ticket],**serial)
    return bind
