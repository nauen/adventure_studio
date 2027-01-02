"""Visually select the room point a figure walks to for a particular object image."""
from dataclasses import replace

from .scumm_project import canonical_json, parse_document
from .studio_object_initial_image import selected_room_object


def set_object_image_walk_point(raw, room_name, object_id, number, point, *, all_images=False):
    doc, room, obj = selected_room_object(raw, room_name, object_id)
    if type(number) is not int or not obj or obj.image_state(number) is None:
        raise ValueError("Bitte zuerst ein vorhandenes Objektbild wählen.")
    offsets = {state: (x, y) for state, x, y in obj.image_walk_points}
    numbers = tuple(state for state, _ in obj.image_states()) if all_images else (number,)
    if point is None:
        for state in numbers:
            offsets.pop(state, None)
    else:
        if (not isinstance(point, (tuple, list)) or len(point) != 2
                or any(type(value) is not int for value in point)
                or not (0 <= point[0] < room.geometry.room_width
                        and 0 <= point[1] < room.geometry.room_height)):
            raise ValueError("Bitte einen Punkt auf der Raumgrafik wählen.")
        for state in numbers:
            offsets[state] = point[0] - obj.x, point[1] - obj.y
    changed = replace(obj, image_walk_points=tuple((s, *offsets[s]) for s in sorted(offsets)))
    updated = replace(room, hotspots=tuple(changed if h is obj else h for h in room.hotspots))
    saved = canonical_json(replace(doc, rooms=tuple(updated if r is room else r for r in doc.rooms)))
    parse_document(saved)
    return saved


def build_image_walk_point_control(gr):
    from PIL import ImageDraw
    from .studio_sequences import render_native_hotspot_preview

    gr.Markdown("**Anlaufpunkt pro Objektbild:** Ein Bild wählen und auf der Raumgrafik "
                "markieren, wohin eine Figur zu diesem Objekt läuft. Bei einer Tür oder einem Objekt, dessen Zustände denselben Zugang haben, anschließend den geprüften Punkt auf alle Bilder übernehmen.")
    picker = gr.Dropdown(label="Bild für den Anlaufpunkt", choices=[], interactive=False,
                         elem_id="native-object-walk-image")
    view = gr.Image(label="Anlaufpunkt auf der Raumgrafik wählen", interactive=False,
                    format="png", height=216, elem_id="native-object-walk-preview")
    position = gr.Textbox(label="Gewählter Anlaufpunkt", interactive=False,
                          elem_id="native-object-walk-point")
    with gr.Row():
        x_pos = gr.Number(label="Raum-X", precision=0, elem_id="native-object-walk-x")
        y_pos = gr.Number(label="Raum-Y", precision=0, elem_id="native-object-walk-y")
        exact = gr.Button("Anlaufpunkt exakt übernehmen", elem_id="native-object-walk-exact")
    reset = gr.Button("Anlaufpunkt zurücksetzen", elem_id="native-object-walk-reset")
    all_images = gr.Button("Diesen Anlaufpunkt auf alle Bildzustände übernehmen", elem_id="native-object-walk-all")

    def draw(raw, room_name, object_id, state):
        _, _, obj = selected_room_object(raw, room_name, object_id)
        if not obj or state is None or obj.image_state(int(state)) is None:
            return None, "", None, None
        dx, dy = obj.image_walk_offset(int(state))
        x, y = obj.x + dx, obj.y + dy
        image = render_native_hotspot_preview(raw, room_name, object_id)
        pen = ImageDraw.Draw(image)
        pen.ellipse((x-5, y-5, x+5, y+5), fill=(24, 21, 29), outline=(255, 255, 255), width=1)
        pen.line((x-3, y, x+3, y), fill=(255, 220, 60), width=1)
        pen.line((x, y-3, x, y+3), fill=(255, 220, 60), width=1)
        return image, f"Bild {state}: {x}, {y}", x, y

    def bind(state, room, obj, report):
        context = gr.State(None)

        def refresh(raw, room_id, object_id, current, previous):
            _, _, item = selected_room_object(raw, room_id, object_id)
            choices = [(f"Bild {number}", str(number)) for number, _ in item.image_states()] if item else []
            choices_values = {value for _, value in choices}
            context_key = (room_id, object_id, tuple(value for _, value in choices))
            same_object = previous is not None and previous[:2] == context_key[:2]
            current = (current if same_object and current in choices_values
                       else choices[0][1] if choices else None)
            # A project write refreshes the preview, but must not overwrite
            # a more recent image choice when that object's choices did not change.
            selection = (gr.skip() if previous == context_key
                         else gr.update(choices=choices, value=current, interactive=bool(choices)))
            return selection, *draw(raw, room_id, object_id, current), context_key

        def store(raw, room_id, object_id, number, point):
            if number is None:
                raise gr.Error("Bitte zuerst ein vorhandenes Objektbild wählen.")
            try:
                updated = set_object_image_walk_point(raw, room_id, object_id, int(number), point)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return updated, *draw(updated, room_id, object_id, number), "Anlaufpunkt übernommen."

        def click(raw, room_id, object_id, number, evt: gr.SelectData):
            return store(raw, room_id, object_id, number, evt.index)

        def store_exact(raw, room_id, object_id, number, x, y):
            return store(raw, room_id, object_id, number, (x, y))

        def share_point(raw, room_id, object_id, number):
            _, _, item = selected_room_object(raw, room_id, object_id)
            if item is None or number is None or item.image_state(int(number)) is None:
                raise gr.Error("Bitte zuerst ein vorhandenes Objektbild wählen.")
            dx, dy = item.image_walk_offset(int(number))
            try:
                updated = set_object_image_walk_point(raw, room_id, object_id, int(number),
                                                      (item.x + dx, item.y + dy), all_images=True)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return updated, *draw(updated, room_id, object_id, number), "Anlaufpunkt für alle Bildzustände übernommen."

        inputs = [state, room, obj, picker]
        serial = {"concurrency_id": "object-image-walk-point", "concurrency_limit": 1}
        gr.on([state.change, room.change, obj.change], refresh, [*inputs, context],
              [picker, view, position, x_pos, y_pos, context], trigger_mode="always_last", show_progress="hidden", **serial)
        picker.input(draw, inputs, [view, position, x_pos, y_pos], show_progress="hidden", **serial)
        view.select(click, inputs, [state, view, position, x_pos, y_pos, report], show_progress="hidden", **serial)
        exact.click(store_exact, [*inputs, x_pos, y_pos], [state, view, position, x_pos, y_pos, report], show_progress="hidden", **serial)
        all_images.click(share_point, inputs, [state, view, position, x_pos, y_pos, report], show_progress="hidden", **serial)
        reset.click(lambda raw, room_id, object_id, number: store(raw, room_id, object_id, number, None),
                    inputs, [state, view, position, x_pos, y_pos, report], show_progress="hidden", **serial)

    return bind
