"""Visual controls for the native ScummC object background key."""

from .scumm_object_background_key import (
    IMAGE_STATES, _read_selection, author_object_background_key, object_background_key_preview,
)


def build_object_background_key_controls(gr):
    with gr.Accordion("Objektbild mit Raumhintergrund füllen", open=False,
                      elem_id="native-object-background-key"):
        gr.Markdown("Wähle für das Objekt einen exakten Palettenplatz. Beim Export ersetzt "
                    "ScummC diesen Platz in allen Objektzuständen durch den Raumhintergrund "
                    "an der Objektposition. Das ist kein durchsichtiger beweglicher Layer.")
        selection = gr.State(None)
        show_state = gr.Dropdown(label="Bildzustand für Vorschau", choices=[],
                                 elem_id="object-key-preview-state")
        key_index = gr.Dropdown(label="Palettenplatz (0–255)", value="none",
                                choices=[("Kein Schlüssel", "none"),
                                         *[(f"Platz {i}", str(i)) for i in range(256)]],
                                elem_id="object-key-index")
        with gr.Row():
            original = gr.Image(label="Unverändertes Objektbild", interactive=False,
                                height=180, format="png")
            composite = gr.Image(label="Mit Raumhintergrund", interactive=False,
                                 height=180, format="png", elem_id="object-key-preview")
        status = gr.Textbox(label="Hintergrundschlüssel", interactive=False,
                            elem_id="object-key-status")
        with gr.Row():
            preview = gr.Button("Schlüssel prüfen", interactive=False, elem_id="object-key-check")
            save = gr.Button("Hintergrundschlüssel speichern", interactive=False, elem_id="object-key-save")

    def get_selected(raw, room_id, object_id, requested):
        try:
            _, _, hotspot = _read_selection(raw, room_id, object_id)
        except ValueError:
            return (None, gr.update(choices=[], value=None), "none", None, None,
                    "Bitte ein Objekt mit einem Bild wählen.", gr.update(interactive=False),
                    gr.update(interactive=False))
        states = [(f"IM0{number}", number) for number, field in IMAGE_STATES.items()
                  if getattr(hotspot, field) is not None]
        state = requested if requested in {number for _, number in states} else states[0][1]
        stored = hotspot.object_background_key
        before, after, count = object_background_key_preview(raw, room_id, object_id, state, stored)
        message = ("Kein Hintergrundschlüssel gespeichert." if stored is None else
                   f"Gespeicherter Platz {stored}: {count} ersetzte Pixel in IM0{state}.")
        return ((room_id, object_id), gr.update(choices=states, value=state),
                "none" if stored is None else str(stored), before, after, message, gr.update(interactive=True), gr.update(interactive=True))

    def input_key(value):
        if value == "none":
            return None
        if value not in {str(i) for i in range(256)}:
            raise ValueError("Bitte einen ganzen Palettenplatz von 0 bis 255 auswählen.")
        return int(value)

    def verify_target(room_id, object_id, loaded):
        if not loaded or tuple(loaded) != (room_id, object_id):
            raise ValueError("Bitte das ausgewählte Objekt erst vollständig laden.")

    def show(raw, room_id, object_id, loaded, state, value):
        try:
            verify_target(room_id, object_id, loaded)
            key = input_key(value)
            before, after, count = object_background_key_preview(raw, room_id, object_id, state, key)
            return before, after, f"Vorschau: {count} ersetzte Pixel in IM0{state}. Noch nicht gespeichert."
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def apply(raw, room_id, object_id, loaded, state, value):
        try:
            verify_target(room_id, object_id, loaded)
            key = input_key(value)
            before, after, count = object_background_key_preview(raw, room_id, object_id, state, key)
            updated = author_object_background_key(raw, room_id, object_id, key)
            name = "Kein Schlüssel" if key is None else f"Platz {key}"
            return updated, before, after, f"{name} gespeichert. IM0{state}: {count} ersetzte Pixel."
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def bind(native_state, room, hotspot):
        # The room and its hotspot choices arrive in separate updates.
        # This read-only callback validates the pair itself and can clear a
        # stale preview. Keep normal preprocessing on explicit edits.
        gr.on([native_state.change, room.change, hotspot.change],
              get_selected, [native_state, room, hotspot, show_state],
              [selection, show_state, key_index, original, composite, status, preview, save],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        inputs = [native_state, room, hotspot, selection, show_state, key_index]
        preview.click(show, inputs, [original, composite, status])
        show_state.input(show, inputs, [original, composite, status])
        save.click(apply, inputs, [native_state, original, composite, status])

    return bind
