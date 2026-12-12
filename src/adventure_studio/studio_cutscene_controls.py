"""Mount the read-only timeline beside the existing action form, not a new project."""
from .studio_cutscene_preview import cutscene_preview


def bind_cutscene_preview(gr, native_state, selected_interaction):
    """Reuse the action selector and refresh after saved edits or project reopen."""
    preview = gr.HTML(value=cutscene_preview(None, None), label="Ablaufspuren",
                      elem_id="studio-cutscene-preview")
    gr.on([native_state.change, selected_interaction.change], cutscene_preview,
          [native_state, selected_interaction], [preview], show_progress="hidden",
          trigger_mode="always_last")
    return preview


def build_cutscene_reorder(gr):
    """Mount the controls in the existing interaction workspace."""
    record = gr.State()
    with gr.Row():
        earlier = gr.Button("Schritt nach vorn", elem_id="studio-cutscene-earlier")
        later = gr.Button("Schritt nach hinten", elem_id="studio-cutscene-later")
        undo = gr.Button("Verschieben rückgängig", interactive=False, elem_id="studio-cutscene-undo")

    def bind(native_state, selected_interaction, selected_step, action_outputs, publish):
        from .studio_cutscene_edit import move_cutscene_step, undo_cutscene_move

        def publish_change(raw, selection, step, command):
            updates = publish(raw, selection, step)
            return {**updates, record: command, undo: gr.update(interactive=command is not None)}

        def mover(direction):
            def apply(raw, selection, step):
                try:
                    changed, pos, command = move_cutscene_step(raw, selection, step, direction)
                except ValueError as exc:
                    raise gr.Error(str(exc)) from exc
                return publish_change(changed, selection, pos, command)

            return apply

        outputs = [*action_outputs, record, undo]
        editors = {"concurrency_id": "native-step-editor", "concurrency_limit": 1, "show_progress": "hidden"}
        for button, direction in ((earlier, "Nach oben"), (later, "Nach unten")):
            button.click(mover(direction), [native_state, selected_interaction, selected_step], outputs, **editors)

        def revert(raw, selection, command):
            if command is None:
                raise gr.Error("Es ist keine Verschiebung zum Rückgängigmachen gewählt.")
            try:
                changed, pos = undo_cutscene_move(raw, selection, command)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return publish_change(changed, selection, pos, None)

        undo.click(revert, [native_state, selected_interaction, record], outputs, **editors)
        selected_interaction.change(lambda: (None, gr.update(interactive=False)), [], [record, undo],
                                    queue=False, show_progress="hidden")
        return earlier, later, undo
    return bind
