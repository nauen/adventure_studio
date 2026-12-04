"""Visually edit the background of an alternate named room palette."""

from .studio_room_palette_sets import (
    edit_room_palette_set, palette_set_fields, preview_room_palette, room_palette_sets,
)


def build_room_palette_set_controls(gr):
    with gr.Accordion("Benannte Raumpaletten", open=False, elem_id="native-room-palette-sets"):
        gr.Markdown("Unterschiedliche Farben für dieselben Pixel speichern. In einer Interaktion "
                    "mit **Raumpalette wechseln** einen Satz oder die Grundpalette auswählen. "
                    "Objekte können dieselben Farbplätze benutzen wie der Hintergrund.")
        selected = gr.Dropdown(label="Palettensatz", choices=[("Neuer Palettensatz", "")], value="",
                               elem_id="native-palette-set-selected")
        name = gr.Textbox(label="Name des Palettensatzes", value="Palettensatz",
                          elem_id="native-palette-set-name")
        edits = gr.Textbox(label="Farbplätze (je Zeile: Nummer = #RRGGBB)", lines=4,
                           placeholder="6=#403060", elem_id="native-palette-set-edits")
        with gr.Row():
            preview = gr.Button("Palettensatz ansehen", elem_id="native-palette-set-preview")
            apply = gr.Button("Palettensatz speichern", elem_id="native-palette-set-save")
            remove = gr.Button("Palettensatz entfernen", elem_id="native-palette-set-remove")
        report = gr.Textbox(label="Palettensatz-Status", interactive=False, elem_id="native-palette-set-status")
        with gr.Row():
            before = gr.Image(label="Grundpalette", interactive=False, format="png")
            after = gr.Image(label="Vorschau des Palettensatzes", interactive=False, format="png",
                             elem_id="native-palette-set-result")

    def options(raw, room, **meta):
        choices = [("Neuer Palettensatz", "")]
        try:
            choices.extend((item.name, item.name) for item in room_palette_sets(raw, room))
        except ValueError:
            pass
        return gr.update(choices=choices, **meta)

    def form(raw, room, selection):
        try:
            return palette_set_fields(raw, room, selection)
        except ValueError:
            return "Palettensatz", ""

    def show(*values):
        try:
            return preview_room_palette(*values)
        except ValueError as exc:
            return f"Kein Palettensatz angezeigt: {exc}", None, None

    def change(raw, room, selection, title, colors):
        try:
            updated = edit_room_palette_set(raw, room, selection, title, colors)
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc
        item = title.strip() if title is not None else selection
        return (updated, options(updated, room, value=item if title is not None else ""),
                f"Palettensatz {item} {'gespeichert' if title is not None else 'entfernt'}.")

    def bind(native_state, native_room):
        inputs = [native_state, native_room, selected]
        fields = [name, edits]

        def new_room(raw, room):
            return options(raw, room, value=""), *form(raw, room, "")

        gr.on([native_state.change, native_room.change], options, [native_state, native_room],
              [selected], show_progress="hidden")
        selected.input(form, inputs, fields, show_progress="hidden")
        native_room.input(new_room, [native_state, native_room], [selected, *fields], show_progress="hidden")
        preview.click(show, [*inputs, *fields], [report, before, after])
        apply.click(change, [*inputs, *fields], [native_state, selected, report])
        remove.click(lambda raw, room, selection: change(raw, room, selection, None, ""),
                     inputs, [native_state, selected, report])

    return bind
