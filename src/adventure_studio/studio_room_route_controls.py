"""Normal room-editor fields for named shared destinations."""
from .scumm_project import parse_document
from .studio_sequences import assign_shared_room_route, save_shared_room_route


def build_room_route_controls(gr):
    gr.Markdown("**Gemeinsames Raumziel:** An mehreren Ausgängen dasselbe benannte Ziel "
                "auswählen. Im Interaktionsablauf lässt es sich für alle zugleich umschalten.")
    with gr.Row():
        route = gr.Dropdown(label="Gemeinsames Ziel bearbeiten", elem_id="studio-shared-route-select")
        label = gr.Textbox(label="Name des Ziels", elem_id="studio-shared-route-label")
        initial = gr.Dropdown(label="Zielraum zu Spielbeginn", elem_id="studio-shared-route-start")
        save = gr.Button("Gemeinsames Ziel speichern", elem_id="studio-shared-route-save")
    with gr.Row():
        door_route = gr.Dropdown(label="Ziel des ausgewählten Ausgangs", elem_id="studio-shared-route-door")
        assign = gr.Button("Ziel am Ausgang speichern", elem_id="studio-shared-route-assign")

    def options(raw, selected, room, hotspot):
        doc = parse_document(raw) if raw else None
        routes = doc.shared_room_routes if doc else ()
        current = next((item for item in routes if item.id == selected), None)
        choices = [(item.label, item.id) for item in routes]
        rooms = [(item.name, item.name) for item in doc.rooms] if doc else []
        active = next((item for item in doc.rooms if item.name == room), None) if doc else None
        door = next((item for item in active.hotspots if item.id == hotspot
                     and item.exit_destination is not None), None) if active else None
        return (gr.update(choices=[("Neues gemeinsames Ziel", None), *choices], value=current.id if current else None),
                current.label if current else "",
                gr.update(choices=rooms, value=current.initial_room if current else None),
                gr.update(choices=[("Festes Ziel der Raumverbindung", None), *choices],
                          value=door.shared_room_route if door else None, visible=door is not None),
                gr.update(visible=door is not None))

    def store(raw, selected, text, room):
        if not raw:
            raise gr.Error("Bitte zuerst ein Projekt laden.")
        try:
            updated, route_id = save_shared_room_route(raw, selected, text, room)
        except ValueError as error:
            raise gr.Error(str(error)) from error
        data = parse_document(updated)
        return (updated, "Gemeinsames Raumziel gespeichert.",
                gr.update(choices=[("Neues gemeinsames Ziel", None),
                                   *((item.label, item.id) for item in data.shared_room_routes)], value=route_id))

    def set_door(raw, room, hotspot, selected):
        if not raw:
            raise gr.Error("Bitte zuerst ein Projekt laden.")
        try:
            return assign_shared_room_route(raw, room, hotspot, selected), "Raumziel für diesen Ausgang gespeichert."
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def bind(state, room, hotspot, report):
        def refresh(raw, selected, current_room, current_hotspot):
            choice, _, rooms, current_door, enabled = options(raw, selected, current_room, current_hotspot)
            # Project/room refreshes must not overwrite unfinished author input.
            return choice, gr.update(choices=rooms["choices"]), current_door, enabled

        state.change(refresh, [state, route, room, hotspot],
                     [route, initial, door_route, assign], preprocess=False,
                     trigger_mode="always_last", show_progress="hidden")
        route.input(lambda *args: options(*args)[1:3], [state, route, room, hotspot],
                    [label, initial], preprocess=False, queue=False,
                    trigger_mode="always_last", show_progress="hidden")
        # A map selection only refreshes the selected door, not a draft name.
        gr.on([room.change, hotspot.change],
              lambda *args: options(*args)[3:],
              [state, route, room, hotspot], [door_route, assign],
              preprocess=False, trigger_mode="always_last", show_progress="hidden")
        save.click(store, [state, route, label, initial], [state, report, route])
        assign.click(set_door, [state, room, hotspot, door_route], [state, report])

    return bind
