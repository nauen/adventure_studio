"""Normal per-call parameter controls for a saved background start step."""

from .studio_nested_cue_inputs import (
    nested_cue_input_selection, nested_cue_result_choices, save_nested_cue_input, save_nested_cue_result,
)


def build_nested_cue_input_controls(gr):
    with gr.Group(visible=False, elem_id="room-cue-call-inputs") as group:
        gr.Markdown("**Startwerte für diesen gespeicherten Schritt**\n"
                    "Eine Eingabe des Zielablaufs wählen. Temporäre Werte werden aus dem aufrufenden Durchlauf übernommen.")
        with gr.Row():
            name = gr.Dropdown(label="Eingabe des Zielablaufs", elem_id="room-cue-call-input")
            source = gr.Dropdown(label="Startwert übernehmen aus", elem_id="room-cue-call-source")
            number = gr.Number(label="Feste Zahl", precision=0, value=0, visible=False,
                               elem_id="room-cue-call-number")
            save = gr.Button("Startwert für diesen Aufruf speichern", elem_id="room-cue-call-save")
    with gr.Row(visible=False, elem_id="room-cue-call-result") as result_group:
        destination = gr.Dropdown(label="Warten und Ergebnis speichern in", elem_id="room-cue-call-result-target",
                                  info="Der eigene Ablauf läuft erst weiter, wenn das Ergebnis da ist.")
        save_result = gr.Button("Aufruf mit Ergebnis speichern", elem_id="room-cue-call-result-save")
    ticket = gr.State()

    def bind(native, room, cue, section, step, branch, status, branch_options):
        selectors = [native, room, cue, section, step, branch]

        def selected(raw, room_id, cue_id, part, index, active_branch):
            if part != "steps" or type(index) is not int:
                return None, ()
            location = branch_options(raw, room_id, cue_id, part).get(active_branch)
            if location is None:
                return None, ()
            path = location[1]
            return nested_cue_input_selection(raw, room_id, cue_id, path, index), path

        def load(raw, room_id, cue_id, part, index, active_branch, current):
            result, _ = selected(raw, room_id, cue_id, part, index, active_branch)
            if not result:
                return (gr.update(visible=False), gr.update(choices=[], value=None),
                        gr.update(choices=[], value=None), gr.update(visible=False), None,
                        gr.update(visible=False), gr.update(choices=[], value=None))
            doc, owner, action, names, options, current_ticket = result
            chosen = current if current in names else names[0] if names else None
            binding = dict(action.argument_bindings).get(chosen, "default")
            literal = type(binding) is int
            choices = nested_cue_result_choices(doc, owner, action)
            value = "independent"
            if action.await_result:
                value = action.result_target if action.result_target.startswith("local:") else f"var:{action.result_target}"
            return (gr.update(visible=bool(names)), gr.update(choices=names, value=chosen),
                    gr.update(choices=options if names else [], value=("number" if literal else binding) if names else None),
                    gr.update(visible=literal, value=binding if literal else 0), current_ticket,
                    gr.update(visible=len(choices) > 1), gr.update(choices=choices, value=value if choices else None))

        controls = [group, name, source, number, ticket, result_group, destination]
        gr.on([native.change, room.change, cue.change, section.change, step.change, branch.change, name.input],
              load, [*selectors, name], controls, trigger_mode="always_last", show_progress="hidden")
        source.input(lambda value: gr.update(visible=value == "number"), [source], [number],
                     show_progress="hidden")

        def adopt(raw, room_id, cue_id, part, index, active_branch, checked, field, value_source, amount):
            try:
                current, path = selected(raw, room_id, cue_id, part, index, active_branch)
                if current is None:
                    raise ValueError("Bitte einen gespeicherten Startschritt auswählen.")
                updated = save_nested_cue_input(raw, room_id, cue_id, path, index, checked, field, value_source, amount)
                return updated, "Startwert für diesen Aufruf gespeichert."
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        save.click(adopt, [*selectors, ticket, name, source, number], [native, status], preprocess=False,
                   show_progress="hidden", concurrency_id="room-cue-editor", concurrency_limit=1)

        def adopt_result(raw, room_id, cue_id, part, index, active_branch, checked, target):
            try:
                current, path = selected(raw, room_id, cue_id, part, index, active_branch)
                if current is None:
                    raise ValueError("Bitte einen gespeicherten Startschritt auswählen.")
                updated = save_nested_cue_result(raw, room_id, cue_id, path, index, checked, target)
                return updated, "Aufruf mit Ergebnis gespeichert." if target != "independent" else "Unabhängiger Start gespeichert."
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc

        save_result.click(adopt_result, [*selectors, ticket, destination], [native, status], preprocess=False,
                          show_progress="hidden", concurrency_id="room-cue-editor", concurrency_limit=1)

    return bind
