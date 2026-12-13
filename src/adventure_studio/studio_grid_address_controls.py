"""Choose reusable puzzle-table coordinates without a Cartesian menu."""
from .scumm_project import game_variable_names, parse_document
from .scumm_state_grid import dynamic_grid_reference
from .scumm_state_lists import state_cell_label


def named_grid_addresses(document, names):
    from .scumm_state_grid import dynamic_grid_cell

    labels = {f"grid:{grid.id}": grid.label for grid in document.state_grids}
    return [(f"Wertetabelle: {state_cell_label(name, labels)}", "var:" + name)
            for name in sorted(names) if dynamic_grid_cell(name) is not None]


def build_grid_address_controls(gr):
    with gr.Group(visible=False, elem_id="grid-address-editor") as panel:
        gr.Markdown("**Tabellenzelle wählen** · Zeile und Spalte können fest sein oder sich im Spiel ändern.")
        with gr.Row():
            table = gr.Dropdown(label="Wertetabelle für die Aktion", elem_id="grid-address-table")
            row = gr.Dropdown(label="Zeile der Tabellenzelle", elem_id="grid-address-row")
            column = gr.Dropdown(label="Spalte der Tabellenzelle", elem_id="grid-address-column")
        with gr.Row():
            source = gr.Button("Als Quelle verwenden", elem_id="grid-address-source")
            target = gr.Button("Als Ziel verwenden", elem_id="grid-address-target")
            condition = gr.Button("Als Bedingung verwenden", elem_id="grid-address-condition")

    draft = gr.State((None, None, None))

    def options(doc, selected, current_row=None, current_column=None):
        grid = next((item for item in doc.state_grids if item.id == selected), None)
        if grid is None:
            return (gr.update(choices=[], value=None),) * 2
        names = [(f"Spielwert: {name}", name) for name in game_variable_names(doc)]

        def axis(length, current):
            choices = [(str(i), i) for i in range(1, length + 1)] + names
            return gr.update(choices=choices, value=current if any(current == value for _, value in choices) else None)

        return axis(len(grid.values), current_row), axis(len(grid.values[0]), current_column)

    def bind(raw, room, kind, sequence, condition_revision, condition_target, action_source, action_target,
             source_choices, target_choices, write_kinds, copy_kind, condition_view, condition_fields):
        def refresh(project, remembered):
            if not project:
                return gr.update(visible=False), gr.update(choices=[], value=None), *options_empty(), (None, None, None)
            doc = parse_document(project)
            choices = [(item.label, item.id) for item in doc.state_grids]
            key, x, y = remembered
            if key not in {identifier for _, identifier in choices}:
                key, x, y = next((identifier for _, identifier in choices), None), None, None
            first, second = options(doc, key, x, y)
            return (gr.update(visible=bool(choices)), gr.update(choices=choices, value=key), first, second,
                    (key, first["value"], second["value"]))

        def options_empty():
            return (gr.update(choices=[], value=None),) * 2

        def switch_table(project, key, remembered):
            if key == remembered[0]:
                return (gr.skip(),) * 3
            return (*(options(parse_document(project), key) if project else options_empty()), (key, None, None))

        gr.on([raw.change, kind.input], refresh, [raw, draft], [panel, table, row, column, draft],
                       trigger_mode="always_last", concurrency_id="native-step-editor", concurrency_limit=1,
                       show_progress="hidden")
        table.input(switch_table, [raw, table, draft], [row, column, draft],
                    trigger_mode="always_last", concurrency_id="native-step-editor", concurrency_limit=1,
                    show_progress="hidden")
        gr.on([row.input, column.input], lambda key, x, y: (key, x, y),
              [table, row, column], draft, trigger_mode="always_last",
              concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")

        def selected_value(project, key, x, y):
            if not project:
                raise gr.Error("Bitte zuerst ein Studio-Projekt öffnen.")
            doc = parse_document(project)
            grid = next((item for item in doc.state_grids if item.id == key), None)
            if grid is None:
                raise gr.Error("Bitte eine vorhandene Wertetabelle wählen.")
            if any(type(axis) is not int and axis not in game_variable_names(doc) for axis in (x, y)):
                raise gr.Error("Bitte eine vorhandene Position oder einen Spielwert pro Achse wählen.")
            if any(type(axis) is int and not 1 <= axis <= length for axis, length in
                   zip((x, y), (len(grid.values), len(grid.values[0])), strict=True)):
                raise gr.Error("Zeile oder Spalte liegt außerhalb der Tabelle.")
            try:
                ref = dynamic_grid_reference(key, x, y)
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return f"Wertetabelle: {state_cell_label(ref, {f'grid:{key}': grid.label})}", "var:" + ref

        def apply(project, key, x, y, area, action, identity, revision, *, destination, condition_controls=()):
            option = selected_value(project, key, x, y)
            if destination == "condition":
                if not identity or not revision or revision[0] != identity:
                    raise gr.Error("Bitte warten, bis die Bedingungen der ausgewählten Interaktion geladen sind.")
                choices = revision[3]
            elif destination == "source":
                if action != copy_kind:
                    raise gr.Error("Bitte als Aktion „Wert übernehmen“ wählen.")
                choices = source_choices(project, area, action)
            else:
                if action not in write_kinds:
                    raise gr.Error("Bitte eine Aktion zum Setzen, Ändern oder Übernehmen eines Spielwerts wählen.")
                choices = target_choices(project, area, action)
            choices = list(choices)
            if all(value != option[1] for _, value in choices):
                choices.append(option)
            # Save the coordinates in the same event that hands them to the action.
            # Widget refreshes alone are not a reliable store for this draft.
            result = gr.update(choices=choices, value=option[1]), (key, x, y)
            if destination == "condition":
                return (*result, *condition_view(project, option[1], identity, area, *condition_controls))
            return result

        inputs = [raw, table, row, column, room, kind, sequence, condition_revision]
        for button, output, destination in ((source, action_source, "source"), (target, action_target, "target")):
            button.click(lambda *args, destination=destination: apply(*args, destination=destination),
                         inputs, [output, draft], concurrency_id="native-step-editor", concurrency_limit=1,
                         show_progress="hidden")

        # Selecting a field through a button is a programmatic update, so its
        # normal .input callbacks would not run. Update the same related inputs.
        read_controls, write_controls = condition_fields
        condition.click(lambda *args: apply(*args[:len(inputs)], destination="condition",
                                             condition_controls=args[len(inputs):]),
                        [*inputs, *read_controls], [condition_target, draft, *write_controls],
                        concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")

    return bind
