"""Initial named properties in the regular room object editor."""

from .scumm_project import parse_document
from .studio_sequences import author_object_starting_classes, create_object_class


def build_object_class_controls(gr):
    selection = gr.State(None)
    subject = gr.Markdown(elem_id="object-class-context")
    with gr.Row():
        properties = gr.Dropdown(label="Eigenschaften beim Spielstart", multiselect=True,
                                 elem_id="object-starting-classes", interactive=False)
        new_name = gr.Textbox(label="Neue Objekteigenschaft", elem_id="object-new-class",
                              placeholder="z. B. Prüfpflichtig", interactive=False)
        save = gr.Button("Starteigenschaften speichern", elem_id="object-classes-save", interactive=False)

    def select(raw, room_id, object_id, previous):
        document = parse_document(raw) if raw else None
        room = next((r for r in document.rooms if r.name == room_id), None) if document else None
        obj = next((h for h in room.hotspots if h.id == object_id), None) if room else None
        if obj is None:
            return (None, "", gr.update(choices=[], value=[], interactive=False),
                    gr.update(value="", interactive=False), gr.update(interactive=False))
        choices = tuple((item.label, item.slot) for item in document.object_classes)
        context = (room_id, object_id, choices, obj.initial_object_classes)
        if previous == context:
            return (gr.skip(),) * 5
        return (context, f"**Eigenschaften für {room_id} / {object_id}**", gr.update(choices=choices, value=list(obj.initial_object_classes), interactive=True),
                gr.update(value="", interactive=True), gr.update(interactive=True))

    def apply(raw, room_id, object_id, loaded, selected, new_label):
        try:
            if not loaded or loaded[:2] != (room_id, object_id):
                raise ValueError("Bitte das ausgewählte Objekt erst vollständig laden.")
            slots = list(selected or ())
            if isinstance(new_label, str) and new_label.strip():
                raw, slot = create_object_class(raw, new_label)
                if slot not in slots:
                    slots.append(slot)
            updated = author_object_starting_classes(raw, room_id, object_id, slots)
            return updated, "Objekt-Starteigenschaften gespeichert.", ""
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def bind(native_state, room, hotspot, report):
        gr.on([native_state.change, room.change, hotspot.change],
              select, [native_state, room, hotspot, selection], [selection, subject, properties, new_name, save],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        save.click(apply, [native_state, room, hotspot, selection, properties, new_name],
                   [native_state, report, new_name])

    return bind
