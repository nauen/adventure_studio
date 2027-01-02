"""Normal review-and-adopt surface for complete original object states."""
from hashlib import sha256
from pathlib import Path
from io import BytesIO
import json
from .scumm_project import parse_document
from .studio_full_object_artwork import prepare_full_object_artwork, adopt_full_object_artwork
from .story_document import parse_story_document
from .studio_image_generation import generated_draft, check_generated_origin
from .studio_object_asset import (object_asset, object_image_request, object_room_reference,
                                 bind_object_images, release_object_images)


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
        with gr.Accordion("Story-Bildauftrag und Original-PNG aufbereiten",open=False,elem_id="object-image-brief"):
            gr.Markdown("Inventargegenstände: transparente Außenränder eines hochauflösenden Originalbilds entfernen. "
                        "Rätselzustände: Referenz der tatsächlichen Raumfläche herunterladen und bearbeiten. "
                        "Optional nur den veränderten Bereich übernehmen (je Zeile native lokale x,y-Punkte eines Polygons; "
                        "Ursprung links oben in der Bildfläche). Außerhalb bleibt das gemalte Grundbild exakt erhalten. "
                        "Die Originaldateien bleiben unverändert. Nur bei ausdrücklich bestätigter Bilderzeugung geht der angezeigte Bildauftrag (bei Rätselzuständen zusätzlich die angezeigte Raumreferenz) an das konfigurierte OpenAI-Bildmodell. Die API kann kostenpflichtig sein.")
            request_button=gr.Button("Bildauftrag und Raumreferenz für aktuelle Fläche erstellen",elem_id="object-image-request-load")
            request=gr.Textbox(label="Story-Bildauftrag",interactive=False,lines=8,elem_id="object-image-request")
            reference=gr.Image(label="Originale Raumreferenz (6-fach vergrößert, PNG-Download)",format="png",interactive=False,elem_id="object-image-reference")
            confirmed=gr.Checkbox(label="Bildauftrag und ggf. angezeigte Raumreferenz an OpenAI senden; API-Kosten können entstehen",value=False,elem_id="object-image-generate-confirm")
            generate=gr.Button("Ein Originalbild erzeugen (Entwurf)",elem_id="object-image-generate")
            generated_status=gr.Textbox(label="Bilderzeugung",interactive=False,elem_id="object-image-generate-status")
            crop_alpha=gr.Checkbox(label="Transparente Außenränder des Inventaroriginals entfernen",value=False,elem_id="object-image-crop")
            polygons=gr.Textbox(label="Nur diesen Rätsel-Bearbeitungsbereich übernehmen (optional)",lines=3,elem_id="object-image-polygons")
            feather=gr.Number(label="Weicher Rand in nativen Pixeln (0–4)",value=0,precision=0,elem_id="object-image-feather")
            bind_image=gr.Checkbox(label="Original-PNGs als geprüfte Story-Ressource speichern",value=False,elem_id="object-image-bind")
            origin=gr.Textbox(label="Herkunft der Originalbilder",value="Original-PNG",elem_id="object-image-origin")
            approval=gr.Textbox(label="Vorhandene oder geprüfte Objektbildfreigabe",interactive=False,elem_id="object-image-approval")
            detach=gr.Button("Objektbildfreigabe aufheben (Grafik bleibt)",interactive=False,elem_id="object-image-detach")
        review=gr.Button("Gemeinsame Bildfläche prüfen",elem_id="full-object-art-review")
        preview=gr.Gallery(label="Native Vorschau der Bildzustände",columns=2,object_fit="contain",
                           elem_id="full-object-art-preview")
        status=gr.Textbox(label="Bildflächen-Prüfbericht",interactive=False,elem_id="full-object-art-status")
        adopt=gr.Button("Geprüfte Bildfläche und Zustände übernehmen",interactive=False,elem_id="full-object-art-adopt")
        loaded,ticket=gr.State(None),gr.State(None)

    def bind(native,room,object_id,report,story,linked):
        serial={"concurrency_id":"full-object-art", "concurrency_limit":1}
        def ctx(raw,room_name,identity,story_raw,is_linked):
            return (room_name,identity,sha256(raw.encode()).hexdigest() if raw else None,
                    sha256(story_raw.encode()).hexdigest() if is_linked else None)

        def current_ref(raw,room_name,identity,story_raw,is_linked):
            if not is_linked:
                return None
            r=next(r for r in parse_document(raw).rooms if r.name==room_name)
            return object_asset(parse_story_document(story_raw),r,identity)

        def approval_text(ref):
            return f"{ref.id}: {ref.source_id}\nFreigegebenes Objektbild SHA256 {ref.digest}" if ref else ""

        def choose(raw,room_name,identity,story_raw,is_linked):
            doc=parse_document(raw) if raw else None
            selected=next((r for r in doc.rooms if r.name==room_name),None) if doc else None
            old=next((h for h in selected.hotspots if h.id==identity),None) if selected else None
            if old is None or old.sprite_pixels is None:
                raise gr.Error("Bitte ein Objekt mit vorhandener Grafik wählen.")
            brief=object_image_request(story_raw,raw,room_name,identity) if is_linked else ""
            ref=current_ref(raw,room_name,identity,story_raw,is_linked)
            return (ctx(raw,room_name,identity,story_raw,is_linked),f"{room_name} / {identity}",old.x,old.y,old.width,old.height,
                    not old.pickup,None,[],f"{len(tuple(old.image_states()))} bestehende Bildzustände geladen.",None,
                    gr.update(interactive=False),brief,None,False,"",0,
                    gr.update(value=False,interactive=bool(brief and not ref)), "Original-PNG",
                    approval_text(ref),gr.update(interactive=ref is not None),False,"")

        load.click(choose,[native,room,object_id,story,linked],
                   [loaded,context,x,y,width,height,base,files,preview,status,ticket,adopt,request,
                    reference,crop_alpha,polygons,feather,bind_image,origin,approval,detach,confirmed,generated_status],**serial)

        def create_request(raw,room_name,identity,bound,left,top,w,h,story_raw,is_linked):
            if bound!=ctx(raw,room_name,identity,story_raw,is_linked):
                raise gr.Error("Bitte das gewählte Objekt erneut laden.")
            try:
                bounds=tuple(map(int,(left,top,w,h)))
                return (object_image_request(story_raw,raw,room_name,identity,bounds) if is_linked else "",
                        object_room_reference(raw,room_name,identity,bounds))
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        request_button.click(create_request,[native,room,object_id,loaded,x,y,width,height,story,linked],
                             [request,reference],**serial)
        def generate_object(raw,room_name,identity,bound,left,top,w,h,story_raw,is_linked,shown,shown_reference,consent):
            if not is_linked or bound!=ctx(raw,room_name,identity,story_raw,is_linked):
                raise gr.Error("Bitte das aktuelle Story-Objekt erneut laden.")
            try:
                if current_ref(raw,room_name,identity,story_raw,is_linked):
                    raise ValueError("Bitte die vorhandene Objektbildfreigabe vor einer Änderung aufheben.")
                bounds=tuple(map(int,(left,top,w,h)))
                current=object_image_request(story_raw,raw,room_name,identity,bounds)
                if not current:
                    raise ValueError("Bitte einen Story-Gegenstand oder ein Story-Rätsel wählen.")
                if shown!=current:
                    raise ValueError("Bitte den aktuellen Bildauftrag und die Raumreferenz erneut laden.")
                kind=json.loads(current)["target_kind"]
                room_asset=next(r for r in parse_document(raw).rooms if r.name==room_name)
                hotspot=next(h for h in room_asset.hotspots if h.id==identity)
                reference_bytes=None
                inventory=kind=="item" and hotspot.pickup
                if inventory:
                    if len(tuple(hotspot.image_states()))!=1:
                        raise ValueError("Für dieses Objekt bitte die geordneten Originalzustände einzeln vorbereiten.")
                elif kind=="puzzle" and not hotspot.pickup and len(tuple(hotspot.image_states()))==2:
                    if shown_reference is None:
                        raise ValueError("Bitte zuerst die aktuelle Raumreferenz anzeigen.")
                    reference_png=BytesIO()
                    object_room_reference(raw,room_name,identity,bounds).save(reference_png,format="PNG")
                    reference_bytes=reference_png.getvalue()
                else:
                    raise ValueError("Dieser direkte Bildauftrag ist für einen Inventargegenstand "
                                     "oder einen Rätselzustand mit gemaltem Grundbild bestimmt. "
                                     "Die übrigen Originalbilder weiterhin importieren.")
                path,source_id=generated_draft(shown,current,consent,transparent=inventory,
                    size="1024x1024" if inventory else "auto",reference=reference_bytes)
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return ([path],not inventory,inventory,source_id,gr.update(value=True,interactive=True),
                    False,"Original-PNG erzeugt. Bitte die native Aufbereitung prüfen; nichts wurde übernommen.",
                    None,gr.update(interactive=False),[], "")

        generate.click(generate_object,[native,room,object_id,loaded,x,y,width,height,story,linked,
                                       request,reference,confirmed],
                       [files,base,crop_alpha,origin,bind_image,confirmed,generated_status,
                        ticket,adopt,preview,status],**serial)

        def read(paths):
            return tuple(Path(path).read_bytes() for path in (paths or ()))

        def check(raw,room_name,identity,bound,left,top,w,h,use_base,paths,crop,mask,soft,
                  story_raw,is_linked,bind_requested,source_id):
            if bound!=ctx(raw,room_name,identity,story_raw,is_linked):
                return [],"Bitte das gewählte Objekt erneut laden.",None,gr.update(interactive=False),gr.skip()
            try:
                data=read(paths)
                result=prepare_full_object_artwork(raw,room_name,identity,left,top,w,h,use_base,data,crop,mask,soft)
                ref=current_ref(raw,room_name,identity,story_raw,is_linked)
                if ref:
                    raise ValueError("Bitte die vorhandene Objektbildfreigabe vor einer Änderung aufheben.")
                plan=None
                summary=""
                if bind_requested:
                    check_generated_origin(source_id,data)
                    if not is_linked:
                        raise ValueError("Bitte ein verbundenes Story-Projekt wählen.")
                    plan=bind_object_images(story_raw,result.project,room_name,identity,data,source_id)
                    summary="NOCH NICHT ÜBERNOMMEN\n"+approval_text(current_ref(result.project,room_name,identity,plan,True))
                return (list(result.previews),f"{result.states} Bildzustände auf gemeinsamer Fläche geprüft. Noch nicht übernommen.",
                        (result.ticket,plan),gr.update(interactive=True),summary)
            except (ValueError,OSError) as exc:
                return [],str(exc),None,gr.update(interactive=False),gr.skip()

        inputs=[native,room,object_id,loaded,x,y,width,height,base,files,crop_alpha,polygons,feather,story,linked,bind_image,origin]
        review.click(check,inputs,[preview,status,ticket,adopt,approval],**serial)
        def save(raw,room_name,identity,bound,left,top,w,h,use_base,paths,crop,mask,soft,
                 story_raw,is_linked,bind_requested,source_id,checked):
            if bound!=ctx(raw,room_name,identity,story_raw,is_linked) or checked is None:
                raise gr.Error("Bitte das gewählte Objekt erneut laden und prüfen.")
            try:
                data=read(paths)
                updated=adopt_full_object_artwork(raw,room_name,identity,left,top,w,h,use_base,data,checked[0],crop,mask,soft)
                if bind_requested:
                    check_generated_origin(source_id,data)
                if current_ref(raw,room_name,identity,story_raw,is_linked):
                    raise ValueError("Bitte die vorhandene Objektbildfreigabe vor einer Änderung aufheben.")
                plan=bind_object_images(story_raw,updated,room_name,identity,data,source_id) if bind_requested and is_linked else None
                if plan!=checked[1] or (bind_requested and not is_linked):
                    raise ValueError("Bitte den aktuellen Bildauftrag und die Herkunft erneut prüfen.")
                saved_story=plan if plan is not None else story_raw
                ref=current_ref(updated,room_name,identity,saved_story,is_linked)
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return (updated,"Bildfläche und Zustände übernommen.",ctx(updated,room_name,identity,saved_story,is_linked),
                    None,gr.update(interactive=False),"Bildfläche und Zustände übernommen.",
                    plan if plan is not None else gr.skip(),approval_text(ref),gr.update(interactive=ref is not None),
                    gr.update(value=False,interactive=bool(is_linked and not ref)))
        adopt.click(save,[*inputs,ticket],[native,status,loaded,ticket,adopt,report,story,approval,detach,bind_image],**serial)

        def release(raw,room_name,identity,story_raw,is_linked,bound):
            if not is_linked or bound!=ctx(raw,room_name,identity,story_raw,is_linked):
                raise gr.Error("Bitte das gewählte Objekt erneut laden.")
            try:
                updated=release_object_images(story_raw,raw,room_name,identity)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return (updated,ctx(raw,room_name,identity,updated,True),None,
                    "Bildfreigabe aufgehoben; Grafik unverändert.","",gr.update(interactive=False),
                    gr.update(value=False,interactive=True),gr.update(interactive=False))
        detach.click(release,[native,room,object_id,story,linked,loaded],
                     [story,loaded,ticket,status,approval,detach,bind_image,adopt],**serial)
    return bind
