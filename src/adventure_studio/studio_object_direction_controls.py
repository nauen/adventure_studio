"""Normal room-object controls for the native approach direction."""
from .scumm_project import parse_document
from .studio_sequences import author_object_approach_direction


def build_object_direction_controls(gr):
    loaded = gr.State(None)
    with gr.Row():
        direction = gr.Dropdown(label="Ausrichtung des ausgewählten Objekts",
                                choices=[("Spielstandard", ""), ("Nord", "N"), ("Ost", "E"),
                                         ("Süd", "S"), ("West", "W")], interactive=False,
                                elem_id="object-approach-direction")
        save = gr.Button("Ausrichtung speichern", elem_id="object-approach-direction-save", interactive=False)

    def select(raw, room_id, object_id, previous):
        room = next((r for r in parse_document(raw).rooms if r.name == room_id), None) if raw else None
        obj = next((h for h in room.hotspots if h.id == object_id), None) if room else None
        context = (room_id, object_id, obj.approach_direction) if obj else None
        if context == previous:
            return gr.skip(), gr.skip(), gr.skip()
        return (context, gr.update(value=(obj.approach_direction or "") if obj else "", interactive=obj is not None),
                gr.update(interactive=obj is not None))

    def apply(raw, room_id, object_id, current, value):
        try:
            if current is None or current[:2] != (room_id, object_id):
                raise ValueError("Bitte warten, bis das ausgewählte Objekt geladen ist.")
            return author_object_approach_direction(raw, room_id, object_id, value or None), "Objektausrichtung gespeichert."
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def bind(native, room, obj, report):
        gr.on([native.change, room.change, obj.change], select, [native, room, obj, loaded],
              [loaded, direction, save], preprocess=False, queue=False,
              trigger_mode="always_last", show_progress="hidden")
        save.click(apply, [native, room, obj, loaded, direction], [native, report])

    return bind
