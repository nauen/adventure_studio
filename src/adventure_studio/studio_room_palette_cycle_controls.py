"""Palette-cycle editor embedded in the visual room workspace."""
from .studio_painted_palette_cycle_controls import build_painted_palette_cycle_controls
from .studio_room_palette_cycles import (
    author_palette_cycle, palette_cycles, palette_index_overview,
    preview_palette_cycle, remove_palette_cycle,
)


def _integer(value):
    if not isinstance(value, (int, float)) or not float(value).is_integer():
        raise ValueError("Palettenindizes und Ticks brauchen ganze Zahlen.")
    return int(value)


def build_room_palette_cycle_controls(gr):
    with gr.Accordion("Hintergrundfarben animieren", open=False, elem_id="native-room-color-cycles"):
        gr.Markdown("Ein Farbzyklus tauscht die Farben auf festen Bildpixeln, etwa für Wasser "
                    "oder Licht. Die Vorschau verändert das Projekt erst beim Speichern.")
        bind_painted_cycle = build_painted_palette_cycle_controls(gr)
        palette = gr.Dataframe(headers=["Palettenplatz", "RGB", "Hintergrundpixel", "Belegung"],
                               datatype=["number", "str", "number", "str"],
                               interactive=False, max_height=220, elem_id="native-cycle-palette")
        selected = gr.Dropdown(label="Farbzyklus", choices=[("Neuer Farbzyklus", "")], value="",
                               elem_id="native-cycle-selected")
        name = gr.Textbox(label="Name des Zyklus", value="Farbzyklus", elem_id="native-cycle-name")
        with gr.Row():
            first = gr.Number(label="Erster Palettenplatz", value=1, precision=0, elem_id="native-cycle-first")
            last = gr.Number(label="Letzter Palettenplatz", value=2, precision=0, elem_id="native-cycle-last")
            period = gr.Number(label="Ticks zwischen Farbwechseln", value=8, precision=0,
                               elem_id="native-cycle-period")
            reverse = gr.Checkbox(label="Rückwärts", elem_id="native-cycle-reverse")
        tick = gr.Number(label="Vorschau nach Ticks", value=8, precision=0, elem_id="native-cycle-tick")
        with gr.Row():
            review = gr.Button("Farbwechsel ansehen", elem_id="native-cycle-preview")
            apply = gr.Button("Farbzyklus speichern", elem_id="native-cycle-save")
            remove = gr.Button("Gewählten Farbzyklus entfernen", elem_id="native-cycle-remove")
        report = gr.Textbox(label="Farbzyklus-Status", interactive=False, elem_id="native-cycle-status")
        with gr.Row():
            before = gr.Image(label="Hintergrund vor dem Farbwechsel", interactive=False, format="png",
                              elem_id="native-cycle-before")
            after = gr.Image(label="Hintergrund am gewählten Tick", interactive=False, format="png",
                             elem_id="native-cycle-after")

    def selection(raw, room):
        choices = [("Neuer Farbzyklus", "")]
        try:
            rows = palette_index_overview(raw, room)
            choices += [(item.name, item.name) for item in palette_cycles(raw, room)]
        except ValueError:
            rows = []
        return rows, gr.update(choices=choices)

    def form(raw, room, current):
        try:
            cycle = next((item for item in palette_cycles(raw, room) if item.name == current), None)
        except ValueError:
            cycle = None
        return (cycle.name, cycle.first, cycle.last, cycle.period_ticks, cycle.reverse
                ) if cycle else ("Farbzyklus", 1, 2, 8, False)

    def fields(title, start, end, ticks, backwards):
        return title, _integer(start), _integer(end), _integer(ticks), backwards

    def preview(raw, room, current, title, start, end, ticks, backwards, display_tick):
        try:
            result = preview_palette_cycle(raw, room, current, *fields(title, start, end, ticks, backwards),
                                           _integer(display_tick))
            return result.summary, result.original, result.progressed
        except ValueError as exc:
            return f"Kein Farbzyklus angezeigt: {exc}", None, None

    def save(raw, room, current, title, start, end, ticks, backwards):
        try:
            updated = author_palette_cycle(raw, room, current, *fields(title, start, end, ticks, backwards))
            _, update = selection(updated, room)
            update["value"] = title
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc
        return updated, update, f"Farbzyklus {title} für {room} gespeichert."

    def delete(raw, room, current):
        try:
            updated = remove_palette_cycle(raw, room, current)
            _, update = selection(updated, room)
            update["value"] = ""
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc
        return updated, update, f"Farbzyklus {current} für {room} entfernt."

    def bind(native_state, native_room, story_state, linked_state):
        bind_painted_cycle(native_state, native_room, story_state, linked_state)
        inputs = [native_state, native_room, selected]
        fields_ = [name, first, last, period, reverse]
        # Refresh the choices without writing a selection captured while a
        # project was loading. The author may have selected a cycle meanwhile.
        gr.on([native_state.change, native_room.change], selection, [native_state, native_room],
              [palette, selected], show_progress="hidden")
        selected.input(form, inputs, fields_, show_progress="hidden")

        def select_room(raw, room):
            rows, update = selection(raw, room)
            update["value"] = ""
            return rows, update, *form(raw, room, "")

        native_room.input(select_room, [native_state, native_room], [palette, selected, *fields_],
                          show_progress="hidden")
        review.click(preview, [*inputs, *fields_, tick], [report, before, after])
        apply.click(save, [*inputs, *fields_], [native_state, selected, report])
        remove.click(delete, inputs, [native_state, selected, report])

    return bind
