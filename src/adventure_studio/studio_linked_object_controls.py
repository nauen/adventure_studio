"""Normal room-editor workflow for a complete linked object appearance."""

from .scumm_export_inspection import inspect_export
from .studio_linked_object import apply_linked_object, linked_object_choices, preview_linked_object


def build_linked_object_controls(gr):
    with gr.Accordion("Objektbildfolge aus einem Spielpaket übernehmen", open=False):
        gr.Markdown("Übernimmt alle sichtbaren Raum-Bilder eines Objekts mit Tiefenmasken und Anlaufpunkten. "
                    "Position, Startbild, Rätsel und Einblendungen bleiben beim gewählten Zielobjekt.")
        with gr.Row():
            source = gr.File(label="SCUMM-v6-Spielpaket (ZIP)", file_types=[".zip"], type="filepath",
                             elem_id="linked-object-archive")
            load = gr.Button("Objekte im Paket anzeigen", elem_id="linked-object-load")
        records = gr.State(())
        token = gr.State()
        with gr.Row():
            item = gr.Dropdown(label="Quellobjekt aus dem Spielpaket", elem_id="linked-object-source")
            review = gr.Button("Objektbildfolge prüfen", elem_id="linked-object-preview")
        note = gr.Markdown(elem_id="linked-object-note")
        images = gr.Gallery(label="Geprüfte Raum-Bilder", interactive=False, format="png", height=250,
                            elem_id="linked-object-images")
        apply = gr.Button("Geprüfte Bildfolge übernehmen", interactive=False, elem_id="linked-object-apply")

    result = [images, note, token, apply]
    options = dict(concurrency_id="linked-object-appearance", concurrency_limit=1, show_progress="hidden")

    def cleared():
        return [], "", None, gr.update(interactive=False)

    def index(path):
        empty = gr.update(choices=[], value=None)
        try:
            if not path:
                raise ValueError("Zuerst ein SCUMM-v6-Spielpaket wählen.")
            rows = inspect_export(path)
            choices = linked_object_choices(rows)
            if not choices:
                raise ValueError("Das Paket enthält keine sichtbaren Raumobjekte.")
        except (ValueError, OSError) as exc:
            return (), empty, [], str(exc), None, gr.update(interactive=False)
        return tuple(row for row in rows if row.in_room and row.tag in ("OBIM", "PALS")), (
            gr.update(choices=choices, value=None)), *cleared()

    def inspect(raw, room, target, rows, key):
        try:
            return *preview_linked_object(raw, room, target, rows, key), gr.update(interactive=True)
        except (ValueError, OSError) as exc:
            return [], str(exc), None, gr.update(interactive=False)

    load.click(index, [source], [records, item, *result], **options)
    source.change(lambda: ((), gr.update(choices=[], value=None), *cleared()), [],
                  [records, item, *result], **options)

    def bind(state, room, target, selectors, native_outputs, report):
        inputs = [state, room, target, records, item]
        gr.on([room.change, target.change, item.input], cleared, [], result, **options)
        review.click(inspect, inputs, result, **options)

        def adopt(raw, room_id, object_id, rows, key, checked):
            try:
                updated = apply_linked_object(raw, room_id, object_id, rows, key, checked)
            except (ValueError, OSError) as exc:
                raise gr.Error(str(exc)) from exc
            return (updated, *selectors(updated, selected_room=room_id, selected_hotspot=object_id),
                    "Objektbilder, Tiefenmasken und Anlaufpunkte übernommen.",
                    "Geprüfte Objektbildfolge übernommen.", None, gr.update(interactive=False))

        apply.click(adopt, [*inputs, token], [state, *native_outputs, report, note, token, apply], **options)

    return bind
