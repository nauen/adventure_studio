"""Starting appearance in the normal object image panel."""
from dataclasses import replace

from .scumm_assets import initially_hidden_objects
from .scumm_project import canonical_json, parse_document


def selected_room_object(raw, room_name, object_id):
    doc = parse_document(raw) if raw else None
    room = next((r for r in doc.rooms if r.name == room_name), None) if doc else None
    obj = next((h for h in room.hotspots if h.id == object_id), None) if room else None
    return doc, room, obj


def _choices(room, obj):
    if not obj or obj.sprite_pixels is None or obj.id in initially_hidden_objects(room):
        return ()
    return (("Automatisch", "auto"), ("Zu Beginn unsichtbar", "0"),
            *((f"Bild {number}", str(number)) for number, _ in obj.image_states()))


def set_object_initial_image(raw, room_name, object_id, choice):
    doc, room, obj = selected_room_object(raw, room_name, object_id)
    if choice not in {value for _, value in _choices(room, obj)}:
        raise ValueError("Bitte ein vorhandenes Startbild wählen. Rätsel- und Dialogobjekte bleiben automatisch verborgen.")
    start = None if choice == "auto" else int(choice)
    updated = replace(room, hotspots=tuple(replace(h, initial_image_state=start) if h is obj else h
                                           for h in room.hotspots))
    saved = canonical_json(replace(doc, rooms=tuple(updated if r is room else r for r in doc.rooms)))
    parse_document(saved)
    return saved


def build_initial_image_control(gr):
    picker = gr.Dropdown(label="Beim Spielstart sichtbares Objektbild", choices=[],
                         interactive=False, elem_id="native-object-initial-image",
                         info="Ändert nur den Spielstart, nicht den Zustand beim Zurückkehren in den Raum.")

    def bind(state, room, obj, report):
        def refresh(raw, room_name, object_id):
            _, selected_room, selected = selected_room_object(raw, room_name, object_id)
            choices = _choices(selected_room, selected)
            value = (str(selected.initial_image_state) if selected.initial_image_state is not None
                     else "auto") if choices else None
            return gr.update(choices=list(choices), interactive=bool(choices), value=value)

        def apply(raw, room_name, object_id, choice):
            try:
                return set_object_initial_image(raw, room_name, object_id, choice), "Startbild übernommen."
            except ValueError as error:
                raise gr.Error(str(error)) from error

        inputs = [state, room, obj]
        gr.on([state.change, room.change, obj.change], refresh, inputs, picker,
              trigger_mode="always_last", show_progress="hidden")
        picker.input(apply, [*inputs, picker], [state, report], show_progress="hidden")

    return bind
