"""A single ordinary Studio authoring workflow to voice a complete role."""
from .studio_role_voices import (apply_role_voice, available_models, local_piper,
                                 prepare_role_voice, role_choices, role_plan, write_voice_preview)


def build_role_voice_controls(gr):
    with gr.Accordion("Ganze Rolle vertonen (lokal)", open=False, elem_id="studio-role-voice"):
        gr.Markdown("Wähle die Rolle und ein lokal installiertes Piper-Modell. "
                    "Lade die Sprechzeilen und prüfe sie vor der Aufnahme; "
                    "vorhandene Aufnahmen bleiben ohne ausdrückliches Ersetzen erhalten. "
                    "Nur die Spalte Sprechtext für Aussprachekorrekturen bearbeiten. "
                    "Das Projekt ändert sich erst beim Übernehmen nach dem Anhören.")
        role = gr.Dropdown(label="Rolle", choices=[], elem_id="studio-voice-role")
        model = gr.Dropdown(label="Lokales Stimmmodell", choices=list(available_models()),
                            elem_id="studio-voice-model")
        overwrite = gr.Checkbox(label="Vorhandene Stimmen dieser Rolle bewusst ersetzen", value=False,
                               elem_id="studio-voice-replace")
        load = gr.Button("Sprechzeilen laden", elem_id="studio-voice-load")
        plan_status = gr.Markdown("Bitte Sprechzeilen laden.", elem_id="studio-voice-plan-status")
        rows = gr.Dataframe(headers=["Zeilen-ID", "Raum", "Untertitel", "Sprechtext"],
                            datatype=["str"]*4, type="array", interactive=True,
                            column_count=4, static_columns=[0, 1, 2], wrap=True,
                            elem_id="studio-voice-plan")
        prepare = gr.Button("Rolle aufnehmen und anhören", interactive=False, elem_id="studio-voice-prepare")
        audio = gr.Audio(label="Alle vorbereiteten Aufnahmen", interactive=False, elem_id="studio-voice-preview")
        status = gr.Markdown("Bitte Projekt und Rolle auswählen.", elem_id="studio-voice-status")
        adopt = gr.Button("Geprüfte Stimmen zuordnen", interactive=False, elem_id="studio-voice-adopt")
        pending = gr.State(None)

    def clear_plan():
        return [], None, None, gr.update(interactive=False), gr.update(interactive=False), "Bitte Sprechzeilen laden."

    def plan(raw, chosen, replace_existing):
        values = role_plan(raw, chosen, replace_existing)
        message = f"{len(values)} Zeilen geladen. Sprechtext bei Bedarf korrigieren." if values else "Keine neuen Sprechzeilen für die Auswahl."
        return values, None, None, gr.update(interactive=False), gr.update(interactive=bool(values)), message

    def prepare_role(raw, chosen, selected_model, replace_existing, table):
        try:
            checked = prepare_role_voice(raw, chosen, replace_existing, table, local_piper(selected_model))
            return (selected_model, checked), write_voice_preview(checked), f"{len(checked.rows)} Zeilen vorbereitet. Noch nicht zugeordnet.", gr.update(interactive=True)
        except (ValueError, OSError, RuntimeError) as error:
            return None, None, f"Keine Aufnahme erstellt: {error}", gr.update(interactive=False)

    def adopt_role(raw, chosen, selected_model, replace_existing, table, ticket):
        try:
            if not ticket or ticket[0] != selected_model:
                raise ValueError("Stimmmodell geändert. Bitte nochmals vorbereiten.")
            checked = ticket[1]
            result = apply_role_voice(raw, chosen, replace_existing, table, checked)
            return result, None, gr.update(interactive=False), f"{len(checked.rows)} Sprachzeilen gespeichert."
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def bind(native):
        def refresh(raw, selected, replace_existing):
            choices = role_choices(raw)
            keys = {key for _,key in choices}
            selected = selected if selected in keys else None
            return gr.update(choices=list(choices), value=selected), *clear_plan()

        plan_outputs = [rows, pending, audio, adopt, prepare, plan_status]
        native.change(refresh, [native, role, overwrite], [role, *plan_outputs],
                      show_progress="hidden", trigger_mode="always_last", concurrency_id="role-voice-record")
        for field in (role, overwrite):
            field.input(clear_plan, None, plan_outputs,
                        show_progress="hidden", trigger_mode="always_last", concurrency_id="role-voice-record")
        load.click(plan, [native, role, overwrite], plan_outputs,
                   show_progress="hidden", concurrency_id="role-voice-record")
        for field in (model, rows):
            field.input(lambda: (None, None, gr.update(interactive=False)), None,
                        [pending, audio, adopt], show_progress="hidden", concurrency_id="role-voice-record")
        prepare.click(prepare_role, [native, role, model, overwrite, rows],
                      [pending, audio, status, adopt], concurrency_id="role-voice-record")
        adopt.click(adopt_role, [native, role, model, overwrite, rows, pending],
                    [native, pending, adopt, status], concurrency_id="role-voice-record")
    return bind
