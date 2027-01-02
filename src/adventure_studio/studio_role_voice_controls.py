"""A single ordinary Studio authoring workflow to voice a complete role."""
from hashlib import sha256

from .studio_role_voices import (apply_role_voice, available_models, local_piper,
                                 prepare_role_voice, role_choices, role_plan, write_voice_preview)


def build_role_voice_controls(gr):
    with gr.Accordion("Ganze Rolle vertonen (lokal)", open=False, elem_id="studio-role-voice"):
        gr.Markdown("Wähle die Rolle und ein lokal installiertes Piper-Modell. "
                    "Lade die Sprechzeilen nach jeder Änderung der Rollenauswahl; "
                    "vorhandene Aufnahmen bleiben ohne ausdrückliches Ersetzen erhalten. "
                    "Aussprachekorrekturen ändern keine Untertitel. "
                    "Das Projekt ändert sich erst beim Übernehmen nach dem Anhören.")
        role = gr.Dropdown(label="Rolle", choices=[], elem_id="studio-voice-role")
        model = gr.Dropdown(label="Lokales Stimmmodell", choices=list(available_models()),
                            elem_id="studio-voice-model")
        overwrite = gr.Checkbox(label="Vorhandene Stimmen dieser Rolle bewusst ersetzen", value=False,
                               elem_id="studio-voice-replace")
        feedback = gr.Checkbox(label="Auch Beschreibungen und Aktionsrückmeldungen der Spielfigur vertonen",
                               value=False, elem_id="studio-voice-feedback")
        load = gr.Button("Sprechzeilen laden", elem_id="studio-voice-load")
        plan_status = gr.Markdown("Bitte Sprechzeilen laden.", elem_id="studio-voice-plan-status")
        table = gr.Dataframe(headers=["Raum", "Untertitel", "Sprechtext"], datatype="str",
                             column_count=3, interactive=False, wrap=True,
                             elem_id="studio-voice-plan")
        line = gr.Dropdown(label="Zeile für Aussprachekorrektur", choices=[], elem_id="studio-voice-line")
        spoken = gr.Textbox(label="Sprechtext", lines=2, elem_id="studio-voice-spoken")
        save = gr.Button("Aussprachekorrektur speichern", elem_id="studio-voice-correct")
        prepare = gr.Button("Rolle aufnehmen und anhören", elem_id="studio-voice-prepare")
        audio = gr.Audio(label="Alle vorbereiteten Aufnahmen", interactive=False, elem_id="studio-voice-preview")
        status = gr.Markdown("Bitte Projekt und Rolle auswählen.", elem_id="studio-voice-status")
        adopt = gr.Button("Geprüfte Stimmen zuordnen", elem_id="studio-voice-adopt")
        rows = gr.State([])
        selection = gr.State(None)
        pending = gr.State(None)

    # Keep line identities and edits in the session, not a browser spreadsheet
    # round-trip. Validate freshness at each explicit action; late UI refreshes
    # must not erase a newly loaded plan or completed preview.
    def display(values):
        return [row[1:] for row in values]

    def plan_identity(raw, chosen, replace_existing, include_feedback):
        return chosen, replace_existing, include_feedback, sha256(raw.encode("utf-8")).hexdigest() if raw else None

    def plan(raw, chosen, replace_existing, include_feedback):
        values = role_plan(raw, chosen, replace_existing, include_feedback)
        choices = [(f"{i + 1}. {row[1]}: {row[2]}", row[0]) for i, row in enumerate(values)]
        policy = "Vorhandene Stimmen ersetzen." if replace_existing else "Vorhandene Stimmen bleiben erhalten."
        label = dict((key, label) for label, key in role_choices(raw, include_feedback)).get(chosen, chosen)
        message = f"{len(values)} Zeilen geladen. {policy} Rolle: {label}. Sprechtext bei Bedarf korrigieren." if values else "Keine neuen Sprechzeilen für die Auswahl."
        first_key, first_text = (values[0][0], values[0][3]) if values else (None, "")
        return values, plan_identity(raw, chosen, replace_existing, include_feedback), display(values), gr.update(choices=choices, value=first_key), first_text, None, None, message

    def current_text(values, key):
        return next((row[3] for row in values if row[0] == key), "")

    def verify_saved(raw, values, selection, chosen, replace_existing, include_feedback, key, text):
        if not values or not selection:
            raise ValueError("Bitte zuerst die Sprechzeilen laden.")
        if selection[:3] != (chosen, replace_existing, include_feedback):
            raise ValueError(f"Rollenauswahl geändert ({chosen}, Ersetzen: {replace_existing}). Bitte Sprechzeilen neu laden.")
        if selection != plan_identity(raw, chosen, replace_existing, include_feedback):
            raise ValueError("Projekt geändert. Bitte Sprechzeilen neu laden.")
        if (key and text != current_text(values, key)) or (not key and text):
            raise ValueError("Bitte die Aussprachekorrektur vor der Aufnahme speichern.")

    def correct(values, key, text):
        if not any(row[0] == key for row in values) or not isinstance(text, str) or not text.strip():
            raise gr.Error("Bitte eine Zeile und ihren Sprechtext auswählen.")
        updated = [[*row[:3], text] if row[0] == key else row for row in values]
        return updated, display(updated), text, None, None, f"{len(updated)} Zeilen geladen. Aussprachekorrektur gespeichert."

    def prepare_role(raw, chosen, selected_model, replace_existing, include_feedback, values, selection, key, text):
        try:
            verify_saved(raw, values, selection, chosen, replace_existing, include_feedback, key, text)
            checked = prepare_role_voice(raw, chosen, replace_existing, values, local_piper(selected_model), include_feedback)
            return (selected_model, checked), write_voice_preview(checked), f"{len(checked.rows)} Zeilen vorbereitet. Noch nicht zugeordnet."
        except (ValueError, OSError, RuntimeError) as error:
            return None, None, f"Keine Aufnahme erstellt: {error}"

    def adopt_role(raw, chosen, selected_model, replace_existing, include_feedback, values, selection, key, text, ticket):
        try:
            verify_saved(raw, values, selection, chosen, replace_existing, include_feedback, key, text)
            if not ticket or ticket[0] != selected_model:
                raise ValueError("Bitte die aktuelle Rolle vorbereiten und anhören.")
            checked = ticket[1]
            result = apply_role_voice(raw, chosen, replace_existing, values, checked, include_feedback)
            return result, None, f"{len(checked.rows)} Sprachzeilen gespeichert."
        except ValueError as error:
            raise gr.Error(str(error)) from error

    def bind(native):
        def refresh(raw, selected, include_feedback):
            choices = role_choices(raw, include_feedback)
            keys = {key for _,key in choices}
            if selected and selected not in keys:
                return gr.update(choices=list(choices), value=None)
            return gr.update(choices=list(choices))

        plan_outputs = [rows, selection, table, line, spoken, pending, audio, plan_status]
        native.change(refresh, [native, role, feedback], role,
                      show_progress="hidden", trigger_mode="always_last", concurrency_id="role-voice-record")
        feedback.input(refresh, [native, role, feedback], role, show_progress="hidden", concurrency_id="role-voice-record")
        load.click(plan, [native, role, overwrite, feedback], plan_outputs,
                   show_progress="hidden", concurrency_id="role-voice-record")
        line.input(current_text, [rows, line], spoken, show_progress="hidden", concurrency_id="role-voice-record")
        save.click(correct, [rows, line, spoken], [rows, table, spoken, pending, audio, plan_status],
                   show_progress="hidden", concurrency_id="role-voice-record")
        inputs = [native, role, model, overwrite, feedback, rows, selection, line, spoken]
        prepare.click(prepare_role, inputs, [pending, audio, status], concurrency_id="role-voice-record")
        adopt.click(adopt_role, [*inputs, pending], [native, pending, status], concurrency_id="role-voice-record")
    return bind
