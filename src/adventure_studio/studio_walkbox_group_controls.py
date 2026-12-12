"""Move or remove selected saved walkboxes as one reviewed edit."""
from functools import partial
from hashlib import sha256
from math import isfinite

from .scumm_project import parse_document
from .studio_sequences import render_room_walkbox_preview
from .studio_walkbox_lifecycle import remove_room_walkboxes, translate_room_walkboxes


def _indices(values):
    return tuple(int(value) if isinstance(value, str) and value.isascii() and value.isdecimal() else value
                 for value in (values or ()))


def group_remove_preview(raw, room, indices):
    if not raw or not room:
        raise ValueError("Bitte zuerst einen Raum im aktiven Projekt wählen.")
    indices = _indices(indices)
    updated = remove_room_walkboxes(raw, room, indices)
    return (sha256(raw.encode()).hexdigest(), room, indices), updated


def group_move_preview(raw, room, indices, horizontal, vertical):
    if not raw or not room:
        raise ValueError("Bitte zuerst einen Raum im aktiven Projekt wählen.")
    if any(type(value) not in (int, float) or not isfinite(value) or int(value) != value
           for value in (horizontal, vertical)):
        raise ValueError("Der Versatz braucht ganze Pixel in X und Y.")
    indices = _indices(indices)
    specification = (sha256(raw.encode()).hexdigest(), room, indices, int(horizontal), int(vertical))
    updated = translate_room_walkboxes(raw, room, indices, specification[3], specification[4])
    if updated == raw:
        raise ValueError("Die Auswahl bleibt unverändert. Gib einen Versatz ein.")
    return specification, updated


def build_walkbox_group_controls(gr):
    gr.Markdown("**Mehrere Laufbereiche bearbeiten**\n"
                "Bereiche auswählen und das Verschieben oder Entfernen zuerst prüfen.")
    with gr.Row():
        selection = gr.Dropdown(label="Laufbereiche", multiselect=True, choices=[], interactive=False, elem_id="native-walkbox-group")
        horizontal = gr.Number(label="Versatz X", value=0, precision=0, elem_id="native-walkbox-group-x")
        vertical = gr.Number(label="Versatz Y", value=0, precision=0, elem_id="native-walkbox-group-y")
        preview_button = gr.Button("Verschiebung prüfen", interactive=False, elem_id="native-walkbox-group-preview")
        remove_button = gr.Button("Entfernen prüfen", interactive=False, elem_id="native-walkbox-group-remove-preview")
    preview_image = gr.Image(label="Vorschau der Laufbereiche nach der Änderung", interactive=False,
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
                return (gr.skip(),) * (4 + len(review_outputs))
            choices = []
            if area:
                for i, box in enumerate(area.walkboxes, 1):
                    name = box.name_bytes.split(b"\0", 1)[0].decode("utf-8", errors="replace")
                    choices.append((f"{i} · {name}" if name else f"Laufbereich {i}", str(i)))
            # A context switch must never keep another room's box numbers.
            return (gr.update(choices=choices, value=[], interactive=bool(choices)),
                    gr.update(interactive=bool(choices)), gr.update(interactive=bool(choices)), context, *reset())

        def proposal(mode, current, selected, indices, dx, dy):
            if mode == "remove":
                return group_remove_preview(current, selected, indices)
            return group_move_preview(current, selected, indices, dx, dy)

        def prepare(mode, current, selected, indices, dx, dy):
            try:
                stamped, updated = proposal(mode, current, selected, indices, dx, dy)
                image = render_room_walkbox_preview(updated, selected, None)
                count = len(set(indices))
                if mode == "remove":
                    names = ", ".join(str(index) for index in sorted(set(_indices(indices))))
                    message = f"Entfernen: Laufbereiche {names}. Die Vorschau zeigt die verbleibenden Bereiche."
                    action = "Ausgewählte Laufbereiche entfernen"
                else:
                    message = (f"{count} Laufbereiche: Versatz X {dx:+g}, Y {dy:+g}. "
                               "Verbindungen und zugeordnete Rätselsperren bleiben erhalten.")
                    action = "Laufbereiche verschieben"
                return ((mode, stamped), gr.update(value=image, visible=True),
                        gr.update(value=message, visible=True), gr.update(value=action, visible=True))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def apply(current, selected, indices, dx, dy, stamped):
            try:
                if stamped is None:
                    raise ValueError("Bitte die Änderung zuerst prüfen.")
                mode, previous = stamped
                now, updated = proposal(mode, current, selected, indices, dx, dy)
                if now != previous:
                    raise ValueError("Der Raum oder die Auswahl hat sich geändert. Bitte erneut prüfen.")
                verb = "entfernt" if mode == "remove" else "verschoben"
                return (updated, f"{selected}: {len(set(indices))} Laufbereiche {verb}.", *reset())
            except ValueError as error:
                raise gr.Error(str(error)) from error

        form = [raw, room, selection, horizontal, vertical]
        review_outputs = [review, preview_image, summary, apply_button]
        gr.on([raw.change, room.change], refresh, [raw, room, selection_context],
              [selection, preview_button, remove_button, selection_context, *review_outputs],
              trigger_mode="always_last", show_progress="hidden", **queue)
        gr.on([selection.input, horizontal.input, vertical.input], reset,
              [], review_outputs, trigger_mode="always_last", show_progress="hidden", **queue)
        preview_button.click(partial(prepare, "move"), form, review_outputs, **queue)
        remove_button.click(partial(prepare, "remove"), form, review_outputs, **queue)
        history.track(apply_button.click, apply, [*form, review], [raw, report, *review_outputs], **queue)

    return bind
