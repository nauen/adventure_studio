"""Stage original room/prop images, review one common fit and adopt together."""
from pathlib import Path

from .scumm_assets import MAX_OBJECT_IMAGE_STATE
from .studio_shared_artwork import ArtSource, apply_shared_artwork, prepare_shared_artwork


def build_shared_artwork_controls(gr):
    with gr.Accordion('Raum- und Objektgrafiken gemeinsam farblich aufbereiten', open=False, elem_id='native-shared-art'):
        gr.Markdown('Gemalte, deckende PNGs gemeinsam farblich aufbereiten. Objektbilder sind passende Raumausschnitte in Objektgröße, keine transparenten Inventar-PNGs. Für jedes Bild Raum und bei Bedarf Objekt oben auswählen, '
                    'zur gemeinsamen Farbauswahl hinzufügen und Original/Ergebnis vergleichen. Große Hintergrundoriginale können vor der gemeinsamen Farbprüfung automatisch auf die native Raumgröße zugeschnitten werden. Die Bilder werden auf gemeinsame Farben abgestimmt. Freie Palettenplätze können dafür ergänzt werden; vorhandene Palettenfarben und andere gezeichnete Bilder bleiben unverändert. '
                    'Bei demselben Hintergrund mit vorhandener Animation können die bereits animierten Pixel erhalten bleiben. Bei neu gemalter Uferlinie den Zyklus vorher entfernen und neu markieren.')
        source = gr.File(label='Originalgrafik (PNG)', type='filepath', file_types=['.png'], elem_id='native-shared-art-source')
        kind = gr.Radio(['Hintergrund','Objektbild'], value='Hintergrund', label='Bildziel', elem_id='native-shared-art-kind')
        state = gr.Dropdown(label='Objektbild-Zustand', choices=[(f'IM0{i}',i) for i in range(1,MAX_OBJECT_IMAGE_STATE+1)], value=1, elem_id='native-shared-art-state')
        fit = gr.Checkbox(label='Originalgemälde auf native Raumgröße zuschneiden und skalieren', value=False, elem_id='native-shared-art-fit')
        keep = gr.Checkbox(label='Dasselbe Gemälde: animierte Pixel unverändert übernehmen', value=False, elem_id='native-shared-art-keep')
        with gr.Row():
            add = gr.Button('Datei dem ausgewählten Ziel zuordnen', elem_id='native-shared-art-add')
            clear = gr.Button('Bildliste leeren', elem_id='native-shared-art-clear')
        listing = gr.Textbox(label='Gemeinsam aufzubereitende Bilder', interactive=False, lines=4, elem_id='native-shared-art-list')
        review = gr.Button('Gemeinsame Palette und Bilder prüfen', elem_id='native-shared-art-review')
        status = gr.Textbox(label='Prüfergebnis', interactive=False, elem_id='native-shared-art-status')
        gallery = gr.Gallery(label='Original und farblich aufbereitetes Bild', columns=2, interactive=False, elem_id='native-shared-art-preview')
        adopt = gr.Button('Geprüfte Bilder gemeinsam übernehmen', interactive=False, elem_id='native-shared-art-adopt')
        staged, ticket = gr.State([]), gr.State(None)

    def caption(s):
        return f'{s.room} / {s.object_id or "Hintergrund"}' + (f' IM0{s.state}' if s.object_id else '')

    def add_source(items, room, obj, mode, requested, preserve, resize, path):
        if not path or not room or mode=='Objektbild' and not obj:
            raise gr.Error('Bitte Datei, Raum und gegebenenfalls Objekt auswählen.')
        new = ArtSource(room,Path(path).read_bytes(),obj if mode=='Objektbild' else None,
                        int(requested),preserve if mode=='Hintergrund' else False,resize if mode=='Hintergrund' else False)
        # Avoid duplicate target: assigning a new source replaces the previous draft only.
        targets = [i for i in items if (i.room,i.object_id,i.state if i.object_id else 0)!=(new.room,new.object_id,new.state if new.object_id else 0)]
        targets.append(new)
        # The bytes are now in the staged list, not the upload widget. Clear
        # the file card so the next picture can be chosen immediately.
        return targets,'\n'.join(caption(s) for s in targets), 'Noch nicht geprüft.', [], None, gr.update(interactive=False), None

    def check(raw,items):
        try:
            r=prepare_shared_artwork(raw,items)
            pictures = [(im,name) for fit in r.images for im,name in ((fit.original,caption(fit.source)+' – Original'), (fit.fitted,caption(fit.source)+' – angepasst'))]
            return f'{len(r.images)} Bilder, {len(r.palette_slots)} gemeinsame Kunstfarbplätze. Farbverlust prüfen. Noch nicht übernommen.',pictures,r.ticket,gr.update(interactive=True)
        except (ValueError,OSError) as exc:
            return str(exc),[],None,gr.update(interactive=False)

    def apply(raw,items,checked):
        try:
            result=apply_shared_artwork(raw,items,checked)
        except (ValueError,OSError) as exc:
            raise gr.Error(str(exc)) from exc
        return result,'Gemeinsam aufbereitete Bilder übernommen.',[], '', 'Bilder übernommen.',[],None,gr.update(interactive=False),None

    reviewed=[status,gallery,ticket,adopt]
    draft=[staged,listing,*reviewed,source]

    def reset():
        return [], '', '', [], None, gr.update(interactive=False), None

    def bind(native,room,obj,report):
        serial={'concurrency_id':'shared-artwork','concurrency_limit':1}
        add.click(add_source,[staged,room,obj,kind,state,keep,fit,source],draft,**serial)
        clear.click(reset,None,draft,**serial)
        review.click(check,[native,staged],reviewed,**serial)
        adopt.click(apply,[native,staged,ticket],[native,report,*draft],**serial)
    return bind, draft, reset
