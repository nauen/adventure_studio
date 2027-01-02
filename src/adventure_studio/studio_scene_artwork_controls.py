"""Reviewed original room composition and seamless static clickable objects."""
from pathlib import Path
from PIL import ImageDraw
from .studio_scene_artwork import room_art_objects, prepare_scene_artwork, adopt_scene_artwork, new_scene_artwork_target
from .studio_image_generation import generated_draft, check_generated_origin
from .scumm_project import parse_document
from .story_document import parse_story_document
from .studio_scene_asset import scene_image_request, background_asset, bind_scene_image, release_scene_image
from hashlib import sha256

def build_scene_artwork(gr):
    with gr.Accordion("Neuen Raum bebildern / Klickbereiche aus der Kulisse übernehmen", open=False, elem_id="scene-artwork"):
        gr.Markdown("Wähle oben den Raum und lade seine Klickbereiche. Ein deckendes Original-PNG darf beliebige Abmessungen haben: Der sichtbare Bereich wird vom Boden aus eingepasst und der neue Raum erhält die vorhandenen Projektfarben. Ein etwaiger automatischer Demo-Lauf entfällt, die gewählte Ankunft bleibt. Für vorhandene Gemälde nur die gewünschten statischen Klickbereiche übernehmen. Die Objektbilder stammen exakt aus der Kulisse; orange Rahmen erscheinen nur in der Vorschau.")
        load = gr.Button("Gewählten Raum laden", elem_id="scene-artwork-load")
        context_label = gr.Textbox(label="Geladener Raum", interactive=False, elem_id="scene-artwork-context")
        with gr.Accordion("Bildauftrag aus der Story und überprüfte Bildfreigabe", open=False, elem_id="scene-image-brief"):
            gr.Markdown("Ein Original-PNG direkt beim eingerichteten Bildanbieter anfragen oder wie bisher selbst hochladen und ausdrücklich als Bildressource der Story freigeben. Die Vorschau zeigt die tatsächliche native Aufbereitung. Die gelbe Linie markiert nur in der Vorschau die Grenze der normalen Spielfläche zur Bedienleiste; im Bild bleibt sie unverändert. Nur bei ausdrücklich bestätigter Bilderzeugung geht der angezeigte Bildauftrag an das konfigurierte OpenAI-Bildmodell (kostenpflichtige API). Eine Freigabe lässt sich aufheben, ohne das Bild zu löschen.")
            brief=gr.Textbox(label="Bildauftrag", interactive=False, lines=10, elem_id="scene-image-request")
            confirmed=gr.Checkbox(label="Angezeigten Bildauftrag an OpenAI senden; API-Kosten können entstehen",value=False,elem_id="scene-image-generate-confirm")
            generate=gr.Button("Ein Originalbild erzeugen (Entwurf)",elem_id="scene-image-generate")
            generated_status=gr.Textbox(label="Bilderzeugung",interactive=False,elem_id="scene-image-generate-status")
            bind_image=gr.Checkbox(label="Original-PNG als geprüfte Story-Ressource speichern", value=False, elem_id="scene-image-bind")
            origin=gr.Textbox(label="Herkunft des Originalbilds", value="Original-PNG", elem_id="scene-image-origin")
            approval=gr.Textbox(label="Vorhandene oder geprüfte Bildfreigabe", interactive=False, elem_id="scene-image-approval")
            detach=gr.Button("Bildfreigabe aufheben (Kulisse bleibt)", interactive=False, elem_id="scene-image-detach")
        source = gr.File(label="Original-PNG für einen neuen Raum (optional)", file_types=[".png"], type="filepath", elem_id="scene-artwork-source")
        height = gr.Number(label="Höhe des sichtbaren Spielbilds", value=144, precision=0, elem_id="scene-artwork-height")
        inherit = gr.Checkbox(label="Ohne gemeinsame Projektfarben: Bedienleisten-Farbvorlage des kompatiblen Raums übernehmen", value=True, elem_id="scene-artwork-ui-colors")
        objects = gr.Dropdown(label="Klickobjekte aus bemaltem Hintergrund", multiselect=True, choices=[], elem_id="scene-artwork-objects")
        review = gr.Button("Kulisse und Klickbereiche prüfen", elem_id="scene-artwork-review")
        preview = gr.Image(format="png", interactive=False, label="Vorschau", elem_id="scene-artwork-preview")
        status = gr.Textbox(label="Prüfergebnis", interactive=False, elem_id="scene-artwork-status")
        adopt = gr.Button("Geprüfte Kulisse und Klickbilder übernehmen", interactive=False, elem_id="scene-artwork-adopt")
        loaded,ticket=gr.State(None),gr.State(None)
    def bind(native,room,report,story,linked):
        serial={"concurrency_id":"scene-artwork", "concurrency_limit":1}
        def ctx(raw,selected,story_raw,is_linked):
            return selected,sha256(raw.encode()).hexdigest(),sha256(story_raw.encode()).hexdigest() if is_linked else None

        def approval_text(ref):
            return f"{ref.id}: {ref.source_id}\nFreigegebenes Bild SHA256 {ref.digest}" if ref else ""

        def choose(raw,selected,story_raw,is_linked):
            if not raw or not any(r.name==selected for r in parse_document(raw).rooms):
                raise gr.Error("Bitte Raum wählen.")
            request=scene_image_request(story_raw,raw,selected) if is_linked else ""
            ref=background_asset(parse_story_document(story_raw),selected) if is_linked else None
            return (ctx(raw,selected,story_raw,is_linked),selected,
                    gr.update(choices=room_art_objects(raw,selected),value=[]),None,None,"",None,
                    gr.update(interactive=False),request,gr.update(value=False,interactive=bool(is_linked and not ref)),
                    "Original-PNG",approval_text(ref),gr.update(interactive=ref is not None),False,"")

        load.click(choose,[native,room,story,linked],
                   [loaded,context_label,objects,source,preview,status,ticket,adopt,brief,bind_image,origin,approval,detach,confirmed,generated_status],**serial)

        def generate_scene(raw,selected,bound,story_raw,is_linked,shown,consent):
            if not is_linked or ctx(raw,selected,story_raw,is_linked)!=bound:
                raise gr.Error("Bitte den aktuellen Story-Raum erneut laden.")
            try:
                target=next(r for r in parse_document(raw).rooms if r.name==selected)
                if (not new_scene_artwork_target(target)
                        or background_asset(parse_story_document(story_raw),selected)):
                    raise ValueError("Bitte einen neuen Raum ohne vorhandene gemalte Kulisse wählen.")
                path,source_id=generated_draft(shown,scene_image_request(story_raw,raw,selected),consent,
                                               transparent=False,size="1536x1024")
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return (path,source_id,gr.update(value=True,interactive=True),False,
                    "Original-PNG erzeugt. Bitte die native Aufbereitung prüfen; nichts wurde übernommen.",
                    None,gr.update(interactive=False),None,"")

        generate.click(generate_scene,[native,room,loaded,story,linked,brief,confirmed],
                       [source,origin,bind_image,confirmed,generated_status,ticket,adopt,preview,status],**serial)

        def check(raw,selected,bound,path,h,ids,copy_colors,story_raw,is_linked,bind_requested,source_id):
            if ctx(raw,selected,story_raw,is_linked)!=bound:
                return None,"Bitte gewählten Raum erneut laden.",None,gr.update(interactive=False),gr.skip()
            try:
                data=Path(path).read_bytes() if path else None
                result=prepare_scene_artwork(raw,selected,data,h,ids,copy_colors)
                approval_plan=None
                summary=approval_text(background_asset(parse_story_document(story_raw),selected)) if is_linked else ""
                if bind_requested:
                    check_generated_origin(source_id,(data,) if data else ())
                    if not is_linked:
                        raise ValueError("Bitte ein verbundenes Story-Projekt wählen.")
                    approval_plan=bind_scene_image(story_raw,result.project,selected,data,source_id)
                    summary="NOCH NICHT ÜBERNOMMEN\n"+approval_text(background_asset(parse_story_document(approval_plan),selected))
                picture=result.image
                if bind_requested:
                    picture=picture.copy()
                    draw=ImageDraw.Draw(picture)
                    for x in range(0,picture.width,12):
                        draw.line((x,144,min(x+7,picture.width-1),144),fill=(255,200,45),width=1)
                return (picture,f"Kulisse und {len(ids or [])} Klickbereiche geprüft. Noch nicht übernommen.",
                        (result.ticket,approval_plan),gr.update(interactive=True),summary)
            except (ValueError,OSError) as exc:
                return None,str(exc),None,gr.update(interactive=False),gr.skip()

        review.click(check,[native,room,loaded,source,height,objects,inherit,story,linked,bind_image,origin],
                     [preview,status,ticket,adopt,approval],**serial)

        def apply(raw,selected,bound,path,h,ids,copy_colors,checked,story_raw,is_linked,bind_requested,source_id):
            if ctx(raw,selected,story_raw,is_linked)!=bound or checked is None:
                raise gr.Error("Bitte gewählten Raum erneut laden und prüfen.")
            try:
                data=Path(path).read_bytes() if path else None
                updated=adopt_scene_artwork(raw,selected,data,h,ids,checked[0],copy_colors)
                if bind_requested:
                    check_generated_origin(source_id,(data,) if data else ())
                plan=bind_scene_image(story_raw,updated,selected,data,source_id) if bind_requested and is_linked else None
                if plan!=checked[1] or (bind_requested and not is_linked):
                    raise ValueError("Bitte den aktuellen Bildauftrag und die Herkunft erneut prüfen.")
                saved_story=plan if plan is not None else story_raw
                ref=background_asset(parse_story_document(saved_story),selected) if is_linked else None
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return (updated,"Kulisse und Klickbilder übernommen.",None,"",None,[],None,"Bilder übernommen.",
                    gr.update(interactive=False),None,saved_story if plan is not None else gr.skip(),approval_text(ref),
                    gr.update(value=False,interactive=bool(is_linked and not ref)),gr.update(interactive=False))

        adopt.click(apply,[native,room,loaded,source,height,objects,inherit,ticket,story,linked,bind_image,origin],
                    [native,report,loaded,context_label,source,objects,preview,status,adopt,ticket,
                     story,approval,bind_image,detach],**serial)

        def release(raw,selected,story_raw,is_linked,bound):
            if not is_linked or bound!=ctx(raw,selected,story_raw,is_linked):
                raise gr.Error("Bitte den gewählten Story-Raum erneut laden.")
            try:
                updated=release_scene_image(story_raw,selected)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return (updated,None,None,"Bildfreigabe aufgehoben; Kulisse unverändert.", "",
                    gr.update(interactive=False),gr.update(value=False,interactive=True),gr.update(interactive=False))

        detach.click(release,[native,room,story,linked,loaded],
                     [story,loaded,ticket,status,approval,detach,bind_image,adopt],**serial)
    return bind
