"""Room-editor selection and controls for a saved name in a named boxd."""
from math import isfinite
from functools import partial

from .studio_walkbox_naming import name_room_walkbox, room_walkbox_name


def load_name_selection(raw, room, index):
    if (not raw or not room or type(index) not in (int, float)
            or not isfinite(index) or int(index) != index):
        return None
    try:
        return room_walkbox_name(raw, room, int(index))
    except ValueError:
        return None


def apply_name_selection(raw, room, index, text, loaded):
    current = load_name_selection(raw, room, index)
    if current is None or current != loaded:
        raise ValueError("Bitte zuerst die aktuelle Walkbox-Auswahl laden.")
    return name_room_walkbox(raw, room, current.number, text)


def build_walkbox_naming_controls(gr):
    with gr.Accordion("Ausgewählte Laufzone benennen", open=False):
        gr.Markdown("Namen werden in der benannten ScummC-Boxdatei gespeichert. "
                    "Das Original-BOXD-Format enthält kein Namensfeld.")
        with gr.Row():
            name = gr.Textbox(label="Walkbox-Name", elem_id="native-box-name")
            save = gr.Button("Walkbox-Namen speichern", interactive=False, elem_id="native-box-name-save")
            clear = gr.Button("Walkbox-Namen löschen", interactive=False, elem_id="native-box-name-clear")
        info = gr.Textbox(label="Aktuell gespeichert", interactive=False, elem_id="native-box-name-info")
    selection = gr.State(None)

    def bind(raw, room, index, report, history=None):
        group = {"concurrency_id": "box-routes-editor", "concurrency_limit": 1}

        def refresh(current, selected, number, previous):
            value = load_name_selection(current, selected, number)
            if value is None:
                return None, "", gr.update(interactive=False), gr.update(interactive=False), ""
            if value == previous:
                return (gr.skip(),) * 5
            note = f"{value.room} · Walkbox {value.number}"
            if not value.supports_name:
                note += ": Original-BOXD hat kein Namensfeld."
            elif value.text is None:
                note += ": Ursprüngliche Namensbytes " + value.raw_name.hex(" ") + " bleiben ohne Änderung erhalten."
            elif not value.raw_name:
                note += ": Kein Name."
            return (value, value.text or "", gr.update(interactive=value.supports_name),
                    gr.update(interactive=value.supports_name and bool(value.raw_name)), note)

        def adopt(deleting, current, selected, number, text, loaded):
            try:
                if not deleting and not text:
                    raise ValueError("Bitte einen Namen eingeben oder den gespeicherten Namen ausdrücklich löschen.")
                changed = apply_name_selection(current, selected, number, "" if deleting else text, loaded)
                verb = "gelöscht" if deleting else "gespeichert"
                return changed, f"Walkbox {loaded.number}: Name {verb}."
            except ValueError as error:
                raise gr.Error(str(error)) from error

        inputs, outputs = [raw, room, index, name, selection], [raw, report]
        for button, deleting in ((save, False), (clear, True)):
            callback = partial(adopt, deleting)
            if history is None:
                button.click(callback, inputs, outputs, **group)
            else:
                history.track(button.click, callback, inputs, outputs, **group)
        gr.on([raw.change, room.change, index.change], refresh, [raw, room, index, selection],
              [selection, name, save, clear, info], trigger_mode="always_last", show_progress="hidden", **group)
    return bind
