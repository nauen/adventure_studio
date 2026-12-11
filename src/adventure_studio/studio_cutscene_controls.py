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
