"""Normal Studio authoring controls for reviewing an AI response."""

from .studio_ai_review import (change_field, check_selection, checked_proposal,
                               choices, describe_changes, editable_fields, field_value,
                               generate_review, start_review, validate_linked_review)


def build_ai_review_controls(gr, ai_button, ai_request, import_button, imported_json):
    review = gr.State(None)
    checked = gr.State(None)
    proposal_details = gr.Textbox(label="Vorschlag: bisher → vorgeschlagen", lines=8, interactive=False)
    selected = gr.CheckboxGroup(label="Änderungen für die Übernahme auswählen", choices=[],
                                elem_id="story-ai-selection")
    with gr.Accordion("Ein vorgeschlagenes Feld bearbeiten", open=False):
        entry = gr.Dropdown(label="Vorgeschlagene Änderung", choices=[], elem_id="story-ai-entry")
        field = gr.Dropdown(label="Feld ändern", choices=[], elem_id="story-ai-field")
        value = gr.Textbox(label="Neuer Feldwert", interactive=False, elem_id="story-ai-value")
        change = gr.Button("Feldwert im Entwurf ändern")
    with gr.Row():
        verify = gr.Button("Auswahl prüfen")
        discard = gr.Button("KI-Entwurf verwerfen")
        apply = gr.Button("Geprüfte Auswahl übernehmen", variant="primary")
    result = gr.Textbox(label="Geprüfte Auswahl", lines=7, interactive=False, elem_id="story-ai-result")

    def cleared(message):
        return (None, None, "", gr.update(choices=[], value=[]),
                gr.update(choices=[], value=None), gr.update(choices=[], value=None), gr.update(value="", interactive=False), message)

    def shown(draft, details):
        options = choices(draft)
        return (draft, None, details, gr.update(choices=options, value=[]),
                gr.update(choices=options, value=None), gr.update(choices=[], value=None), gr.update(value="", interactive=False),
                "Noch nichts übernommen. Wähle die gewünschten Änderungen aus.")

    def from_provider(raw, request):
        from .ai_provider import generate_openai_operations
        try:
            return shown(*generate_review(raw, request, generate_openai_operations))
        except (ValueError, TypeError) as error:
            return cleared(f"Kein gültiger Vorschlag: {error}")

    def from_import(raw, response):
        try:
            return shown(*start_review(raw, response))
        except (ValueError, TypeError) as error:
            return cleared(f"Kein gültiger Vorschlag: {error}")

    def fields(draft, index):
        options = editable_fields(draft, index) if draft is not None and index is not None else []
        return gr.update(choices=options, value=None), gr.update(value="", interactive=False)

    def read_field(draft, index, key):
        if draft is not None and index is not None and key:
            return gr.update(value=field_value(draft, index, key), interactive=True)
        return gr.update(value="", interactive=False)

    def edit(draft, index, key, new_value, old_details):
        if draft is None or index is None or not key:
            return draft, None, old_details, "Bitte zuerst Änderung und Feld wählen."
        try:
            revised = change_field(draft, index, key, new_value)
            return revised, None, old_details, "Entwurf geändert. Prüfe die Auswahl mit dem neuen Wert."
        except (ValueError, TypeError) as error:
            return draft, None, old_details, f"Feldwert nicht geändert: {error}"

    def validate(raw, draft, indices, native_raw, linked):
        try:
            candidate = check_selection(raw, draft, indices)
            validate_linked_review(candidate.proposal, native_raw, linked)
            return candidate, "NOCH NICHT ÜBERNOMMEN\n" + describe_changes(candidate.proposal)
        except (ValueError, TypeError) as error:
            return None, f"Auswahl nicht übernommen: {error}"

    def bind(state, pending, refreshed, report, confirm, story_queue, native_state, native_linked):
        outputs = [review, checked, proposal_details, selected, entry, field, value, result]
        lock = {"concurrency_id": story_queue, "concurrency_limit": 1}
        ai_button.click(from_provider, [state, ai_request], outputs, **lock)
        import_button.click(from_import, [state, imported_json], outputs, **lock)
        entry.input(fields, [review, entry], [field, value], **lock)
        field.input(read_field, [review, entry, field], [value], **lock)
        change.click(edit, [review, entry, field, value, proposal_details],
                     [review, checked, proposal_details, result], **lock)
        verify.click(validate, [state, review, selected, native_state, native_linked], [checked, result], **lock)
        discard.click(lambda: cleared("KI-Entwurf verworfen; Story unverändert."), None, outputs, **lock)

        def commit(raw, draft, indices, candidate, native_raw, linked):
            try:
                accepted = checked_proposal(raw, draft, indices, candidate)
                validate_linked_review(accepted, native_raw, linked)
            except (TypeError, ValueError) as error:
                raise gr.Error(str(error)) from error
            return (*confirm(raw, accepted, native_raw, linked), *cleared("Auswahl übernommen."))

        apply.click(commit, [state, review, selected, checked, native_state, native_linked],
                    [state, pending, *refreshed, report, *outputs], **lock)

    return bind
