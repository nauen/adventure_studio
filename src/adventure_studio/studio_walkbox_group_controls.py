"""Move selected saved walkboxes as one reviewed edit in the room workspace."""
from hashlib import sha256
from math import isfinite

from .scumm_project import parse_document
from .studio_sequences import render_room_walkbox_preview
from .studio_walkbox_lifecycle import translate_room_walkboxes


def group_move_preview(raw, room, indices, horizontal, vertical):
    if not raw or not room:
        raise ValueError("Bitte zuerst einen Raum im aktiven Projekt wählen.")
    if any(type(value) not in (int, float) or not isfinite(value) or int(value) != value
           for value in (horizontal, vertical)):
        raise ValueError("Der Versatz braucht ganze Pixel in X und Y.")
    indices = tuple(int(value) if isinstance(value, str) and value.isascii() and value.isdecimal() else value
                    for value in (indices or ()))
    specification = (sha256(raw.encode()).hexdigest(), room, indices, int(horizontal), int(vertical))
    updated = translate_room_walkboxes(raw, room, indices, specification[3], specification[4])
    if updated == raw:
        raise ValueError("Die Auswahl bleibt unverändert. Gib einen Versatz ein.")
    return specification, updated


def build_walkbox_group_controls(gr):
    gr.Markdown("**Laufbereiche gemeinsam verschieben**\n"
                "So bleiben die Kanten und Verbindungen innerhalb der Auswahl zusammen.")
    with gr.Row():
        selection = gr.Dropdown(label="Laufbereiche", multiselect=True, choices=[], interactive=False, elem_id="native-walkbox-group")
        horizontal = gr.Number(label="Versatz X", value=0, precision=0, elem_id="native-walkbox-group-x")
        vertical = gr.Number(label="Versatz Y", value=0, precision=0, elem_id="native-walkbox-group-y")
        preview_button = gr.Button("Verschiebung prüfen", interactive=False, elem_id="native-walkbox-group-preview")
    preview_image = gr.Image(label="Vorschau der verschobenen Laufbereiche", interactive=False,
                             height=300, visible=False, elem_id="native-walkbox-group-image")
    summary = gr.Markdown(visible=False, elem_id="native-walkbox-group-summary")
    apply_button = gr.Button("Laufbereiche verschieben", variant="primary", visible=False,
                             elem_id="native-walkbox-group-apply")
    review = gr.State(None)
    selection_context = gr.State(None)

    def bind(raw, room, report, history):
        queue = {"concurrency_id": "box-routes-editor", "concurrency_limit": 1}

        def reset():
            return None, gr.update(value=None, visible=False), gr.update(visible=False), gr.update(visible=False)

        def refresh(current, selected, previous):
            document = parse_document(current) if current else None
            area = next((entry for entry in document.rooms if entry.name == selected), None) if document else None
            context = (document.id, area.name, area.walkboxes) if area else None
            if context == previous:
                return (gr.skip(),) * (3 + len(review_outputs))
            choices = []
            if area:
                for i, box in enumerate(area.walkboxes, 1):
                    name = box.name_bytes.split(b"\0", 1)[0].decode("utf-8", errors="replace")
                    choices.append((f"{i} · {name}" if name else f"Laufbereich {i}", str(i)))
            # A context switch must never keep another room's box numbers.
            return (gr.update(choices=choices, value=[], interactive=bool(choices)),
                    gr.update(interactive=bool(choices)), context, *reset())

        def prepare(current, selected, indices, dx, dy):
            try:
                stamped, updated = group_move_preview(current, selected, indices, dx, dy)
                image = render_room_walkbox_preview(updated, selected, None)
                count = len(set(indices))
                return (stamped, gr.update(value=image, visible=True),
                        gr.update(value=f"{count} Laufbereiche: Versatz X {dx:+g}, Y {dy:+g}. "
                                  "Verbindungen und zugeordnete Rätselsperren bleiben erhalten.", visible=True),
                        gr.update(visible=True))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def apply(current, selected, indices, dx, dy, stamped):
            try:
                now, updated = group_move_preview(current, selected, indices, dx, dy)
                if now != stamped:
                    raise ValueError("Der Raum oder die Auswahl hat sich geändert. Bitte erneut prüfen.")
                return (updated, f"{selected}: {len(set(indices))} Laufbereiche verschoben.", *reset())
            except ValueError as error:
                raise gr.Error(str(error)) from error

        form = [raw, room, selection, horizontal, vertical]
        review_outputs = [review, preview_image, summary, apply_button]
        gr.on([raw.change, room.change], refresh, [raw, room, selection_context],
              [selection, preview_button, selection_context, *review_outputs],
              trigger_mode="always_last", show_progress="hidden", **queue)
        gr.on([selection.input, horizontal.input, vertical.input], reset,
              [], review_outputs, trigger_mode="always_last", show_progress="hidden", **queue)
        preview_button.click(prepare, form, review_outputs, **queue)
        history.track(apply_button.click, apply, [*form, review], [raw, report, *review_outputs], **queue)

    return bind
