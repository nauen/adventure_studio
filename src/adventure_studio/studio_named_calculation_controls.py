"""Visual authoring of reusable calculations beside the other puzzle values."""
from unicodedata import normalize

from .scumm_project import parse_document
from .scumm_value_calculation import CALCULATION_OPERATORS
from .studio_sequences import remove_named_calculation, save_named_calculation


def formula_definition(raw, identifier):
    return next((item for item in parse_document(raw).named_calculations
                 if item.id == identifier), None) if raw else None


def build_named_calculation_controls(gr):
    from .studio_formula_draft import formula_part, formula_parts, formula_preview, replace_formula_part

    with gr.Group(elem_id="named-calculation-editor"):
        gr.Markdown("### Wiederverwendbare Berechnungen\n"
                    "Eine Formel einmal anlegen und in mehreren Objektaktionen anwenden.")
        with gr.Row():
            pick = gr.Dropdown(label="Vorhandene Berechnung", elem_id="named-calculation-select")
            new = gr.Button("Neue Berechnung", elem_id="named-calculation-new")
        with gr.Row():
            label = gr.Textbox(label="Name der Berechnung", elem_id="named-calculation-label")
            names = gr.Textbox(label="Namen der Eingaben (eine pro Zeile)", lines=2,
                               elem_id="named-calculation-inputs")
        preview = gr.Textbox(value="0", label="Rechenweg", interactive=False, elem_id="named-calculation-preview")
        with gr.Row():
            part = gr.Dropdown(choices=[("Ergebnis: 0", "part:")], value="part:",
                               label="Teil des Rechenwegs auswählen", elem_id="named-calculation-part")
            kind = gr.Radio(choices=("Zahl", "Eingabe", "Rechenart"), value="Zahl", label="Diesen Teil ändern in",
                            elem_id="named-calculation-kind")
        with gr.Row():
            number = gr.Number(value=0, label="Feste Zahl", precision=0, elem_id="named-calculation-number")
            parameter = gr.Dropdown(label="Benannte Eingabe", visible=False, elem_id="named-calculation-parameter")
            operator = gr.Dropdown(choices=CALCULATION_OPERATORS, value="+", label="Rechenart", visible=False,
                                   elem_id="named-calculation-operator")
        apply = gr.Button("Teil übernehmen", elem_id="named-calculation-apply")
        with gr.Row():
            use_fallback = gr.Checkbox(label="Bei Division durch null ein Ersatzergebnis verwenden",
                                       elem_id="named-calculation-use-fallback")
            fallback = gr.Number(value=0, label="Ersatzergebnis", precision=0, visible=False,
                                 elem_id="named-calculation-fallback")
        with gr.Row():
            save = gr.Button("Berechnung speichern", elem_id="named-calculation-save")
            delete = gr.Button("Berechnung entfernen", elem_id="named-calculation-delete")
        report = gr.Textbox(label="Berechnungsstatus", interactive=False, elem_id="named-calculation-report")
        source = gr.State(None)
        draft = gr.State(0)

    def inputs(text):
        return tuple(normalize("NFC", line.strip()) for line in (text or "").splitlines() if line.strip())

    def options(raw, **selected):
        definitions = parse_document(raw).named_calculations if raw else ()
        return gr.update(choices=[(item.label, item.id) for item in definitions], **selected)

    def part_fields(expression, path, text):
        current = formula_part(expression, path or "")
        selected_kind = "Rechenart" if isinstance(current, tuple) else "Eingabe" if isinstance(current, str) else "Zahl"
        choices = list(dict.fromkeys(inputs(text)))
        return (selected_kind,
                gr.update(value=current if selected_kind == "Zahl" else 0, visible=selected_kind == "Zahl"),
                gr.update(choices=choices, value=current if current in choices else None,
                          visible=selected_kind == "Eingabe"),
                gr.update(value=current[0] if selected_kind == "Rechenart" else "+",
                          visible=selected_kind == "Rechenart"))

    def part_options(expression, selection):
        return gr.update(choices=[(label, "part:" + path) for label, path in formula_parts(expression)],
                         value="part:" + selection)

    def selection(raw_path):
        if not isinstance(raw_path, str) or not raw_path.startswith("part:"):
            raise ValueError("Bitte einen Teil des Rechenwegs auswählen.")
        return raw_path[5:]

    def display(item, message=""):
        expression = item.expression if item else 0
        text = "\n".join(item.inputs) if item else ""
        alternative = item.zero_divisor_result if item else None
        return (item.label if item else "", text, formula_preview(expression), part_options(expression, ""),
                *part_fields(expression, "", text), alternative is not None,
                gr.update(value=alternative if alternative is not None else 0, visible=alternative is not None),
                item, expression, message)

    fields = [label, names, preview, part, kind, number, parameter, operator,
              use_fallback, fallback, source, draft, report]

    def bind(native):
        native.change(options, [native], [pick], trigger_mode="always_last", show_progress="hidden")
        pick.input(lambda raw, selected: display(formula_definition(raw, selected)),
                   [native, pick], fields, show_progress="hidden")
        new.click(lambda: (gr.update(value=None), *display(None)), [], [pick, *fields], show_progress="hidden")

        def load_part(expression, raw_path, text):
            try:
                return part_fields(expression, selection(raw_path), text)
            except ValueError as error:
                raise gr.Error(str(error)) from error

        part.input(load_part, [draft, part, names], [kind, number, parameter, operator], show_progress="hidden")
        use_fallback.input(lambda enabled: gr.update(visible=enabled), [use_fallback], [fallback],
                           show_progress="hidden")
        kind.input(lambda value: tuple(gr.update(visible=value == mode)
                                       for mode in ("Zahl", "Eingabe", "Rechenart")),
                   [kind], [number, parameter, operator], show_progress="hidden")

        def update_inputs(text, chosen):
            choices = list(dict.fromkeys(inputs(text)))
            return gr.update(choices=choices, value=chosen if chosen in choices else None)

        names.input(update_inputs, [names, parameter], [parameter], preprocess=False,
                    trigger_mode="always_last", show_progress="hidden")

        def apply_part(expression, raw_path, text, part_kind, value, chosen, operation):
            try:
                path = selection(raw_path)
                before = formula_part(expression, path)
                if part_kind == "Zahl" and type(value) is int and -32768 <= value <= 32767:
                    replacement = value
                elif part_kind == "Eingabe" and chosen in inputs(text):
                    replacement = chosen
                elif part_kind == "Rechenart" and operation in {value for _, value in CALCULATION_OPERATORS}:
                    replacement = (operation, *before[1:]) if isinstance(before, tuple) else (operation, before, 1)
                else:
                    raise ValueError("Bitte eine gültige Zahl, benannte Eingabe oder Rechenart wählen.")
                expression = replace_formula_part(expression, path, replacement)
                return (expression, formula_preview(expression), part_options(expression, path),
                        *part_fields(expression, path, text), "")
            except ValueError as error:
                raise gr.Error(str(error)) from error

        apply.click(apply_part, [draft, part, names, kind, number, parameter, operator],
                    [draft, preview, part, kind, number, parameter, operator, report],
                    show_progress="hidden")

        def check(raw, selected, stored):
            if not raw:
                raise ValueError("Bitte zuerst ein Studio-Projekt öffnen.")
            if selected is not None and (stored is None or stored != formula_definition(raw, selected)):
                raise ValueError("Bitte die Berechnung erneut auswählen.")

        def save_formula(raw, selected, stored, title, text, expression, use_alternative, adjustment):
            try:
                check(raw, selected, stored)
                raw, identifier = save_named_calculation(raw, selected, title, inputs(text), expression,
                                                         adjustment if use_alternative else None)
                return (raw, options(raw, value=identifier),
                        *display(formula_definition(raw, identifier), "Berechnung gespeichert."))
            except ValueError as error:
                return (*(gr.skip() for _ in range(len(fields) + 1)), str(error))

        def delete_formula(raw, selected, stored):
            try:
                check(raw, selected, stored)
                raw = remove_named_calculation(raw, selected)
                return raw, options(raw, value=None), *display(None, "Berechnung entfernt.")
            except ValueError as error:
                raise gr.Error(str(error)) from error

        save.click(save_formula, [native, pick, source, label, names, draft, use_fallback, fallback],
                   [native, pick, *fields], concurrency_id="named-calculation", concurrency_limit=1)
        delete.click(delete_formula, [native, pick, source], [native, pick, *fields],
                     concurrency_id="named-calculation", concurrency_limit=1)

    return bind
