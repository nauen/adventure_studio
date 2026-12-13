"""Visual authoring of reusable calculations beside the other puzzle values."""
from unicodedata import normalize

from .scumm_project import parse_document
from .scumm_value_calculation import CALCULATION_OPERATORS
from .studio_sequences import remove_named_calculation, save_named_calculation


def formula_definition(raw, identifier):
    return next((item for item in parse_document(raw).named_calculations
                 if item.id == identifier), None) if raw else None


def formula_fields(item):
    """Describe the visual form without flattening more complex imported definitions."""
    if item is None:
        return "", "", "+", 1, 0
    if len(item.inputs) != 1 or item.zero_divisor_result is not None:
        return None
    name, = item.inputs
    expression = item.expression
    offset = 0
    if (isinstance(expression, tuple) and len(expression) == 3 and expression[0] == "+"
            and isinstance(expression[1], tuple) and type(expression[2]) is int):
        _, expression, offset = expression
    if not (isinstance(expression, tuple) and len(expression) == 3
            and expression[1] == name and type(expression[2]) is int):
        return None
    operator, _, number = expression
    return item.label, name, operator, number, offset


def build_named_calculation_controls(gr):
    with gr.Group(elem_id="named-calculation-editor"):
        gr.Markdown("### Wiederverwendbare Berechnungen\n"
                    "Eine Formel einmal anlegen und in mehreren Objektaktionen anwenden, "
                    "etwa um einen Messwert umzurechnen. Den Eingabewert pro Aktion wählen.")
        with gr.Row():
            pick = gr.Dropdown(label="Vorhandene Berechnung", elem_id="named-calculation-select")
            new = gr.Button("Neue Berechnung", elem_id="named-calculation-new")
        with gr.Row():
            label = gr.Textbox(label="Name der Berechnung", elem_id="named-calculation-label")
            name = gr.Textbox(label="Name der Eingabe", elem_id="named-calculation-input")
        with gr.Row():
            operator = gr.Dropdown(choices=CALCULATION_OPERATORS, value="+", label="Rechenart",
                                   elem_id="named-calculation-operator")
            number = gr.Number(value=1, label="Rechnen mit dieser Zahl", precision=0,
                               elem_id="named-calculation-number")
            offset = gr.Number(value=0, label="Danach addieren (optional)", precision=0,
                               elem_id="named-calculation-offset")
        with gr.Row():
            save = gr.Button("Berechnung speichern", elem_id="named-calculation-save")
            delete = gr.Button("Berechnung entfernen", elem_id="named-calculation-delete")
        report = gr.Textbox(label="Berechnungsstatus", interactive=False, elem_id="named-calculation-report")
        snapshot = gr.State(None)

    def options(raw, **selected):
        definitions = parse_document(raw).named_calculations if raw else ()
        return gr.update(choices=[(item.label, item.id) for item in definitions], **selected)

    def display(item, message=""):
        values = formula_fields(item)
        if values is None:
            values = (item.label, " · ".join(item.inputs), "+", None, None)
            message = "Diese Formel kann mit diesem Editor nicht geändert werden."
        return (*values, item, gr.update(interactive=formula_fields(item) is not None), message)

    fields = [label, name, operator, number, offset, snapshot, save, report]

    def bind(native):
        native.change(options, [native], [pick], trigger_mode="always_last", show_progress="hidden")
        pick.input(lambda raw, selected: display(formula_definition(raw, selected)),
                   [native, pick], fields, show_progress="hidden")
        new.click(lambda: (gr.update(value=None), *display(None)), [], [pick, *fields], show_progress="hidden")

        def check(raw, selected, stored):
            if not raw:
                raise ValueError("Bitte zuerst ein Studio-Projekt öffnen.")
            if selected is not None and (stored is None or stored != formula_definition(raw, selected)):
                raise ValueError("Bitte die Berechnung erneut auswählen.")

        def save_formula(raw, selected, stored, title, parameter, operation, value, adjustment):
            try:
                check(raw, selected, stored)
                if formula_fields(stored) is None:
                    raise ValueError("Diese Formel kann mit diesem Editor nicht geändert werden.")
                parameter = normalize("NFC", parameter.strip())
                expression = (operation, parameter, value)
                if adjustment not in (0, None):
                    expression = ("+", expression, adjustment)
                raw, identifier = save_named_calculation(raw, selected, title, (parameter,), expression)
                return (raw, options(raw, value=identifier),
                        *display(formula_definition(raw, identifier), "Berechnung gespeichert."))
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def delete_formula(raw, selected, stored):
            try:
                check(raw, selected, stored)
                raw = remove_named_calculation(raw, selected)
                return raw, options(raw, value=None), *display(None, "Berechnung entfernt.")
            except ValueError as error:
                raise gr.Error(str(error)) from error

        save.click(save_formula, [native, pick, snapshot, label, name, operator, number, offset],
                   [native, pick, *fields], concurrency_id="named-calculation", concurrency_limit=1)
        delete.click(delete_formula, [native, pick, snapshot], [native, pick, *fields],
                     concurrency_id="named-calculation", concurrency_limit=1)

    return bind
