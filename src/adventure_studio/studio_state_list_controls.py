"""Normal project-wide puzzle list controls in the interaction editor."""
from .scumm_project import parse_document
from .studio_sequences import remove_state_list, save_state_list


VALUE_FORMATS = (("Ganze Zahlen", "word"), ("Zeichencodes (0–255)", "byte"))
VALUE_FORMAT_INFO = "Gilt ab einem neuen Spiel. Bei Zeichencodes beginnt die Zählung nach 255 wieder bei 0."


def byte_format(value):
    if value not in ("word", "byte"):
        raise ValueError("Bitte ein Werteformat wählen.")
    return value == "byte"


def build_state_list_controls(gr):
    with gr.Group(elem_id="state-list-editor"):
        gr.Markdown("### Wertelisten für Rätsel\n"
                    "Eine Liste hält zusammengehörige Spielwerte. Wähle ihre Plätze später "
                    "in den Aktionen und Bedingungen aus. Die Startwerte gelten für ein neues Spiel.")
        with gr.Row():
            pick = gr.Dropdown(label="Werteliste", elem_id="state-list-select")
            name = gr.Textbox(label="Name der Werteliste", elem_id="state-list-name")
            clear = gr.Button("Neue Werteliste")
        storage = gr.Radio(choices=VALUE_FORMATS, value="word", label="Werteformat",
                           info=VALUE_FORMAT_INFO, elem_id="state-list-storage")
        values = gr.Dataframe(value=[[0]], headers=["Startwert"], datatype="number", type="array",
                              column_count=1,
                              show_row_numbers=True, interactive=True, label="Listenplätze",
                              elem_id="state-list-values")
        with gr.Row():
            add = gr.Button("Platz hinzufügen", elem_id="state-list-add")
            save = gr.Button("Werteliste speichern", elem_id="state-list-save")
            delete = gr.Button("Werteliste entfernen")
        report = gr.Textbox(label="Wertelisten-Status", interactive=False, elem_id="state-list-report")

        loaded = gr.State(None)

    def options(raw, selected=None, *, activate=False):
        entries = parse_document(raw).state_lists if raw else ()
        return gr.update(choices=[(item.label, item.id) for item in entries],
                         **({"value": selected} if activate else {}))

    def show_list(raw, selected):
        entries = parse_document(raw).state_lists if raw else ()
        item = next((item for item in entries if item.id == selected), None)
        return ("", [[0]], None, "word") if item is None else (
            item.label, [[v] for v in item.values], item, "byte" if item.byte_storage else "word")

    def bind(native):
        # A queued raw refresh may still hold the empty picker from before
        # creating a list. Only a deliberate selection resets the draft.
        native.change(options, [native], [pick], trigger_mode="always_last", show_progress="hidden")
        pick.input(show_list, [native, pick], [name, values, loaded, storage], show_progress="hidden")
        clear.click(lambda: (gr.update(value=None), "", [[0]], None, "word", ""),
                    [], [pick, name, values, loaded, storage, report], show_progress="hidden")
        add.click(lambda rows: [*(rows or []), [0]], [values], [values], show_progress="hidden")

        def check_loaded(raw, selected, snapshot):
            if raw is None:
                raise ValueError("Zuerst ein Studio-Projekt öffnen.")
            if selected is not None:
                current = show_list(raw, selected)[2]
                if current is None or current != snapshot:
                    raise ValueError("Bitte die Werteliste erneut auswählen.")

        def save_list(raw, selected, title, rows, snapshot, format_value="word"):
            try:
                check_loaded(raw, selected, snapshot)
                if not rows or any(not isinstance(row, (tuple, list)) or len(row) != 1 for row in rows):
                    raise ValueError("Jeder Listenplatz braucht einen Startwert.")
                updated, identifier = save_state_list(raw, selected, title, [row[0] for row in rows],
                                                      byte_storage=byte_format(format_value))
                return (updated, options(updated, identifier, activate=True),
                        show_list(updated, identifier)[2], "Werteliste gespeichert.")
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        def delete_list(raw, selected, snapshot):
            try:
                check_loaded(raw, selected, snapshot)
                updated = remove_state_list(raw, selected)
                return updated, options(updated, activate=True), "", [[0]], None, "word", "Werteliste entfernt."
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        save.click(save_list, [native, pick, name, values, loaded, storage], [native, pick, loaded, report],
                   concurrency_id="state-list-editor", concurrency_limit=1)
        delete.click(delete_list, [native, pick, loaded], [native, pick, name, values, loaded, storage, report],
                     concurrency_id="state-list-editor", concurrency_limit=1)

    return bind
