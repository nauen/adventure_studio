"""Room-editor selection and controls for each Walkbox's native scale mode."""
from math import isfinite

from .studio_walkbox_history_controls import tracked_walkbox_event
from .studio_walkbox_scaling import author_walkbox_scaling, select_walkbox_scaling


def load_scale_selection(raw, room, index):
    if (not raw or not room or type(index) not in (int, float)
            or not isfinite(index) or int(index) != index):
        return None
    try:
        return select_walkbox_scaling(raw, room, int(index))
    except ValueError:
        return None


def apply_scale_selection(raw, room, index, mode, amount, slot, loaded):
    current = load_scale_selection(raw, room, index)
    if current is None or current != loaded:
        raise ValueError("Bitte die ausgewählte Walkbox und ihre Skalierung erneut laden.")
    value = amount if mode == "fixed" else slot
    if type(value) not in (int, float) or not isfinite(value) or int(value) != value:
        raise ValueError("Bitte einen ganzen Maßstab oder einen Perspektiv-Slot wählen.")
    return author_walkbox_scaling(raw, room, current.number, mode, int(value))


def build_walkbox_scaling_controls(gr):
    with gr.Accordion("Maßstab der ausgewählten Walkbox", open=False):
        gr.Markdown("Wähle einen festen Maßstab oder eine im Raum angelegte Perspektivkurve. "
                    "Das ändert nur die ausgewählte Walkbox. 255 entspricht Originalgröße.")
        mode = gr.Radio(choices=[("Fester Maßstab", "fixed"), ("Perspektiv-Slot", "slot")],
                        value="fixed", label="Maßstabstyp", elem_id="native-box-scale-mode")
        with gr.Row():
            amount = gr.Number(value=255, minimum=1, maximum=255, precision=0,
                               label="Fester Wert", elem_id="native-box-scale-fixed")
            slot = gr.Dropdown(choices=[], label="Perspektiv-Slot", elem_id="native-box-scale-slot")
            save = gr.Button("Walkbox-Maßstab übernehmen", interactive=False,
                             elem_id="native-box-scale-save")
        info = gr.Textbox(label="Aktuell gespeichert", interactive=False, elem_id="native-box-scale-info")
    selection = gr.State(None)

    def bind(raw, room, index, report, history=None):
        group = {"concurrency_id": "box-routes-editor", "concurrency_limit": 1}

        def refresh(current_raw, picked_room, number, previous):
            current = load_scale_selection(current_raw, picked_room, number)
            if current is None:
                return None, "fixed", 255, gr.update(choices=[], value=None), gr.update(interactive=False), ""
            if current == previous:
                return (gr.skip(),) * 6
            label = f"{current.room} · Walkbox {current.number}: "
            if current.mode == "fixed":
                label += f"fester Wert {current.value}"
            else:
                label += f"Perspektiv-Slot {current.value}"
            if not current.slots:
                label += ". In diesem Raum ist noch kein gültiger Perspektiv-Slot angelegt."
            fixed = current.value if current.mode == "fixed" and 1 <= current.value <= 255 else 255
            selected = current.value if current.mode == "slot" and current.value in current.slots else None
            return (current, current.mode, fixed, gr.update(choices=list(current.slots), value=selected),
                    gr.update(interactive=True), label)

        def adopt(current_raw, picked_room, number, chosen, fixed, curve, loaded):
            try:
                changed = apply_scale_selection(current_raw, picked_room, number, chosen, fixed, curve, loaded)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return changed, f"Walkbox {loaded.number}: Maßstab gespeichert."

        gr.on([raw.change, room.change, index.change], refresh, [raw, room, index, selection],
              [selection, mode, amount, slot, save, info], trigger_mode="always_last",
              show_progress="hidden", **group)
        tracked_walkbox_event(save.click, history)(adopt, [raw, room, index, mode, amount, slot, selection], [raw, report], **group)

    return bind
