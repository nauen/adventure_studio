"""Ordinary costume import controls; no exported files to unpack by hand."""

from .scumm_export_inspection import inspect_export
from .studio_linked_costume import add_linked_costume, linked_costume_choices, preview_linked_costume


def build_linked_costume_controls(gr, project):
    gr.Markdown("**Kostüm aus einem Spielpaket übernehmen**\n\n"
                "Wähle die Palette des Raums, in dem das Kostüm erscheinen soll. "
                "Das muss nicht der Raum sein, in dem das Spiel die Kostümdatei ablegt. "
                "Figuren, Skripte und Tonzuordnungen werden nicht übernommen.")
    with gr.Row():
        source = gr.File(label="SCUMM-v6-Spielpaket (ZIP)", file_types=[".zip"], type="filepath",
                         elem_id="linked-costume-archive")
        load = gr.Button("Kostüme im Paket anzeigen", elem_id="linked-costume-load")
    rows = gr.State(())
    ticket = gr.State()
    with gr.Row():
        costume = gr.Dropdown(label="Kostüm im Spielpaket", elem_id="linked-costume-choice")
        palette = gr.Dropdown(label="Raum für die Farben", elem_id="linked-costume-palette")
        name = gr.Textbox(label="Neuer Kostümname", elem_id="linked-costume-name")
    preview = gr.Button("Kostümkopie in Vorschau prüfen", elem_id="linked-costume-preview")
    image = gr.Image(label="Vorschau mit gewählter Raumpalette", interactive=False,
                     elem_id="linked-costume-image", format="png", height=190)
    note = gr.Markdown(elem_id="linked-costume-note")
    apply = gr.Button("Kostümkopie ins Projekt übernehmen", interactive=False,
                      elem_id="linked-costume-apply")
    result = [image, note, ticket, apply]
    options = dict(concurrency_id="linked-costume", concurrency_limit=1, show_progress="hidden")

    def cleared():
        return None, "", None, gr.update(interactive=False)

    def index(path):
        empty = gr.update(choices=[], value=None)
        try:
            if not path:
                raise ValueError("Zuerst ein SCUMM-v6-Spielpaket wählen.")
            records = inspect_export(path)
            costumes, palettes = linked_costume_choices(records)
            if not costumes or not palettes:
                raise ValueError("Das Spielpaket benötigt klassische Kostüme und Raumpaletten.")
        except (ValueError, OSError) as exc:
            return (), empty, empty, None, str(exc), None, gr.update(interactive=False)
        return tuple(row for row in records if row.tag in ("COST", "PALS")), (
            gr.update(choices=costumes, value=None)), gr.update(choices=palettes, value=None), *cleared()

    def review(raw, label, records, choice, colors):
        try:
            rendered, summary, token = preview_linked_costume(raw, label, records, choice, colors)
            return rendered, summary, token, gr.update(interactive=True)
        except (ValueError, OSError) as exc:
            return None, str(exc), None, gr.update(interactive=False)

    load.click(index, [source], [rows, costume, palette, *result], **options)
    source.change(lambda: ((), gr.update(choices=[], value=None), gr.update(choices=[], value=None), *cleared()),
                  [], [rows, costume, palette, *result], **options)
    gr.on([costume.input, palette.input, name.input, project.change], cleared, [], result, **options)
    mutation_inputs = [project, name, rows, costume, palette, ticket]
    preview.click(review, mutation_inputs[:-1], result, **options)

    def bind(native_asset_edit, mutation_outputs):
        apply.click(lambda *args: native_asset_edit(add_linked_costume, *args),
                    mutation_inputs, mutation_outputs, **options)

    return bind
