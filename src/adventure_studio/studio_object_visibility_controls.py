"""Room editor controls for visibility tied to another object's state."""

from .scumm_project import parse_document
from .studio_sequences import author_object_parent


def build_object_visibility_controls(gr):
    gr.Markdown("**Sichtbarkeit des ausgewählten Objekts**\n\n"
                "Ein Schalter kann z. B. erst sichtbar und anklickbar sein, "
                "wenn die Abdeckung den Zustand 2 hat. Ohne Abhängigkeit gilt "
                "nur der eigene Zustand des Objekts.")
    selection = gr.State(None)
    with gr.Row():
        parent = gr.Dropdown(label="Sichtbar abhängig von", value="", choices=[("Kein anderes Objekt", "")],
                             elem_id="object-visibility-parent", interactive=False)
        state = gr.Dropdown(label="Wenn dieses Objekt den Zustand hat", choices=list(range(16)),
                            value=None, elem_id="object-visibility-state", interactive=False)
        save = gr.Button("Sichtbarkeit speichern", elem_id="object-visibility-save", interactive=False)

    def select(raw, room_id, object_id, previous):
        room = next((r for r in parse_document(raw).rooms if r.name == room_id), None) if raw else None
        obj = next((h for h in room.hotspots if h.id == object_id), None) if room else None
        choices = [("Kein anderes Objekt", "")]
        if obj is None:
            return (None, gr.update(choices=choices, value="", interactive=False),
                    gr.update(value=None, interactive=False), gr.update(interactive=False))
        choices.extend((h.label or h.id, h.id) for h in room.hotspots if h.id != obj.id)
        context = (room_id, object_id, tuple(choices), obj.parent_id, obj.parent_state)
        if previous == context:
            return (gr.skip(),) * 4
        return (context, gr.update(choices=choices, value=obj.parent_id or "", interactive=True),
                gr.update(value=obj.parent_state, interactive=obj.parent_id is not None), gr.update(interactive=True))

    def apply(raw, room_id, object_id, loaded, parent_id, parent_state):
        try:
            if not loaded or loaded[:2] != (room_id, object_id):
                raise ValueError("Bitte das ausgewählte Objekt erst vollständig laden.")
            updated = author_object_parent(raw, room_id, object_id, parent_id or None,
                                           parent_state if parent_id else None)
            return updated, "Objektsichtbarkeit gespeichert."
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def bind(native_state, room, hotspot, report):
        gr.on([native_state.change, room.change, hotspot.change],
              select, [native_state, room, hotspot, selection], [selection, parent, state, save],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        parent.input(lambda value: gr.update(interactive=bool(value)), parent, state,
                     show_progress="hidden")
        save.click(apply, [native_state, room, hotspot, selection, parent, state], [native_state, report])

    return bind
