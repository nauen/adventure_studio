"""Normal authoring panel for classic two-dimensional puzzle values."""

from .scumm_project import parse_document
from .studio_state_list_controls import VALUE_FORMAT_INFO, VALUE_FORMATS, byte_format
from .studio_sequences import remove_state_grid, save_state_grid


def reshape_grid(rows, columns, vertical, offset):
    """Grow or trim only the trailing edge; existing coordinates stay stable."""
    if vertical:
        if offset > 0:
            return [*rows, [0] * columns]
        return rows[:-1] if len(rows) > 1 else rows
    if offset > 0:
        return [[*row, 0] for row in rows]
    return [row[:-1] for row in rows] if columns > 1 else rows


def build_state_grid_controls(gr):
    with gr.Group(elem_id="state-grid-editor"):
        gr.Markdown("### Wertetabellen für Rätsel\n"
                    "Für ein Schaltbrett oder andere Rätsel mit Zeilen und Spalten. "
                    "Eine Zelle lässt sich in Aktionen und Bedingungen auswählen.")
        with gr.Row():
            pick = gr.Dropdown(label="Wertetabelle", elem_id="state-grid-select")
            name = gr.Textbox(label="Name der Wertetabelle", elem_id="state-grid-name")
            clear = gr.Button("Neue Wertetabelle", elem_id="state-grid-new")
        storage = gr.Radio(choices=VALUE_FORMATS, value="word", label="Werteformat",
                           info=VALUE_FORMAT_INFO, elem_id="state-grid-storage")
        cells = gr.Dataframe(value=[[0]], headers=["Spalte 1"], datatype="number", type="array",
                             column_count=1, show_row_numbers=True, interactive=True, label="Startwerte", elem_id="state-grid-values")
        with gr.Row():
            row_add = gr.Button("Zeile hinzufügen", elem_id="state-grid-add-row")
            col_add = gr.Button("Spalte hinzufügen", elem_id="state-grid-add-column")
            row_remove = gr.Button("Letzte Zeile entfernen")
            col_remove = gr.Button("Letzte Spalte entfernen")
        with gr.Row():
            save = gr.Button("Wertetabelle speichern", elem_id="state-grid-save")
            delete = gr.Button("Wertetabelle entfernen", elem_id="state-grid-delete")
        report = gr.Textbox(label="Wertetabellen-Status", interactive=False, elem_id="state-grid-report")
        selected_grid = gr.State(None)

    def options(raw, selected=None, *, select=False):
        grids = parse_document(raw).state_grids if raw else ()
        return gr.update(choices=[(item.label, item.id) for item in grids],
                         **({"value": selected} if select else {}))

    def display(rows):
        value = [list(row) for row in rows]
        columns = len(value[0])
        return gr.update(value=value, column_count=columns,
                         headers=[f"Spalte {i}" for i in range(1, columns + 1)])

    def lookup(raw, selected):
        if raw is None:
            return None
        return next((item for item in parse_document(raw).state_grids if item.id == selected), None)

    def show(raw, selected):
        current = lookup(raw, selected)
        return ("", display([[0]]), None, "word", "") if current is None else (
            current.label, display(current.values), current, "byte" if current.byte_storage else "word", ""
        )

    def bind(native):
        native.change(options, [native], [pick], trigger_mode="always_last", show_progress="hidden")
        pick.input(show, [native, pick], [name, cells, selected_grid, storage, report], show_progress="hidden")
        clear.click(lambda: (gr.update(value=None), *show(None, None)), [],
                    [pick, name, cells, selected_grid, storage, report], show_progress="hidden")
        for button, vertical, offset in ((row_add, True, 1), (row_remove, True, -1),
                                         (col_add, False, 1), (col_remove, False, -1)):
            def resize(rows, vertical=vertical, offset=offset):
                rows = rows or [[0]]
                return display(reshape_grid(rows, len(rows[0]), vertical, offset))
            button.click(resize, [cells], [cells], show_progress="hidden")

        def check_current(raw, selected, snapshot):
            if raw is None:
                raise ValueError("Zuerst ein Studio-Projekt öffnen.")
            if selected is not None and (snapshot is None or snapshot != lookup(raw, selected)):
                raise ValueError("Bitte die Wertetabelle erneut auswählen.")

        def save_grid(raw, selected, title, rows, snapshot, format_value="word"):
            try:
                check_current(raw, selected, snapshot)
                document, identifier = save_state_grid(raw, selected, title, rows, byte_storage=byte_format(format_value))
                return document, options(document, identifier, select=True), lookup(document, identifier), "Wertetabelle gespeichert."
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        def delete_grid(raw, selected, snapshot):
            try:
                check_current(raw, selected, snapshot)
                document = remove_state_grid(raw, selected)
                return document, options(document, select=True), "", display([[0]]), None, "word", "Wertetabelle entfernt."
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        save.click(save_grid, [native, pick, name, cells, selected_grid, storage],
                   [native, pick, selected_grid, report], concurrency_id="state-grid", concurrency_limit=1)
        delete.click(delete_grid, [native, pick, selected_grid],
                     [native, pick, name, cells, selected_grid, storage, report], concurrency_id="state-grid", concurrency_limit=1)

    return bind
