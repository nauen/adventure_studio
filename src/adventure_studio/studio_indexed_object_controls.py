"""Review indexed artwork before adding it to a selected native object state."""

from pathlib import Path

from .scumm_assets import MAX_OBJECT_IMAGE_STATE
from .studio_indexed_object_review import review_indexed_object


def _bytes(path):
    if not path:
        raise ValueError("Bitte ein indiziertes Objektbild wählen.")
    return Path(path).read_bytes()


def build_indexed_object_controls(gr, apply_review):
    with gr.Accordion("Indiziertes Objektbild mit festen Palettenplätzen übernehmen",
                      open=False, elem_id="native-indexed-object-image"):
        gr.Markdown("Wähle einen Bildzustand und ein indiziertes Bild oder ein Studio-Objektgrafikpaket. "
                    "Ein einzelnes Bild behält vorhandene Tiefenmasken. Ein Paket ersetzt Bild und Masken "
                    "dieses Zustands gemeinsam. Die Raumpalette bleibt unverändert.")
        state = gr.Dropdown(label="Ziel-Bildzustand", value=1,
                            choices=[(f"IM0{index}",index) for index in range(1, MAX_OBJECT_IMAGE_STATE + 1)],
                            elem_id="native-indexed-object-image-state")
        file = gr.File(label="Indiziertes Objektbild (BMP, PNG oder Grafikpaket-ZIP)", type="filepath",
                       file_types=[".bmp",".png",".zip"], elem_id="native-indexed-object-image-file")
        review = gr.Button("Objektbild-Indizes prüfen", elem_id="native-indexed-object-image-review")
        summary = gr.Textbox(label="Prüfergebnis", interactive=False,
                             elem_id="native-indexed-object-image-status")
        snapshot = gr.Image(label="Vorschau des geprüften Objektbildes",
                            format="png", interactive=False, elem_id="native-indexed-object-image-preview")
        ticket = gr.State()
        apply = gr.Button("Geprüftes indiziertes Objektbild übernehmen", interactive=False,
                          elem_id="native-indexed-object-image-apply")

    def clear():
        return "", None, None, gr.update(interactive=False)

    def preview(raw, room, object_id, requested, path):
        try:
            if not raw:
                raise ValueError("Bitte zuerst ein Projekt öffnen.")
            verified = review_indexed_object(raw,_bytes(path),room,object_id,requested)
            art = verified.artwork
            slots = ", ".join(map(str,verified.used_indices[:16]))
            if len(verified.used_indices)>16:
                slots += f" und {len(verified.used_indices)-16} weitere"
            note = (f"{room}/{object_id} IM0{requested}: {art.width} × {art.height} Pixel. "
                    f"Belegte Palettenplätze: {slots}. Noch nicht übernommen.")
            if verified.masks is not None:
                note += f" Beim Übernehmen werden die Tiefenmasken dieses Zustands durch {len(verified.masks)} Masken aus dem Paket ersetzt."
            return note, art.preview(), verified.ticket, gr.update(interactive=True)
        except (ValueError,OSError) as exc:
            return f"Kein gültiges Objektbild: {exc}",None,None,gr.update(interactive=False)

    def bind(native_state, native_room, native_hotspot, native_selectors, native_outputs, native_report):
        inputs = [native_state,native_room,native_hotspot,state,file]
        preview_outputs = [summary,snapshot,ticket,apply]
        for field in (file,state,native_room,native_hotspot):
            field.change(clear,None,preview_outputs,show_progress="hidden")
        review.click(preview,inputs,preview_outputs)

        def adopt(raw, room, object_id, requested, path, checked):
            try:
                if not raw:
                    raise ValueError("Bitte zuerst ein Projekt öffnen.")
                updated = apply_review(raw,_bytes(path),room,object_id,requested,checked)
            except (ValueError,OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return (updated,*native_selectors(updated,selected_room=room,selected_hotspot=object_id),
                    f"Indiziertes Objektbild für {room}/{object_id} IM0{requested} gespeichert.",
                    "Geprüfte Objektpixel und ihre Palettenplätze übernommen.",
                    None,gr.update(interactive=False))
        apply.click(adopt,[*inputs,ticket],
                    [native_state,*native_outputs,native_report,summary,ticket,apply])

    return bind
