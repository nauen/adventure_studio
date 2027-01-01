"""Normal Studio authoring controls for reviewing an AI response."""

from .studio_ai_review import (change_field, check_selection, checked_proposal,
                               choices, describe_changes, editable_fields, field_value,
                               generate_review, start_review, validate_linked_review,
                               start_new_review, generate_new_review, check_new_selection, checked_new_proposal)


def build_ai_review_controls(gr, ai_button, ai_request, import_button, imported_json, *, new_project=False):
    prefix='new-story-ai' if new_project else 'story-ai'
    review = gr.State(None)
    checked = gr.State(None)
    proposal_details = gr.Textbox(label="Vorschlag: bisher → vorgeschlagen", lines=8, interactive=False)
    selected = gr.CheckboxGroup(label="Änderungen für die Übernahme auswählen", choices=[],
                                elem_id=f"{prefix}-selection")
    with gr.Accordion("Ein vorgeschlagenes Feld bearbeiten", open=False):
        entry = gr.Dropdown(label="Vorgeschlagene Änderung", choices=[], elem_id=f"{prefix}-entry")
        field = gr.Dropdown(label="Feld ändern", choices=[], elem_id=f"{prefix}-field")
        value = gr.Textbox(label="Neuer Feldwert", interactive=False, elem_id=f"{prefix}-value")
        change = gr.Button("Feldwert im Entwurf ändern")
    with gr.Row():
        verify = gr.Button("Auswahl prüfen")
        discard = gr.Button("KI-Entwurf verwerfen")
        apply = gr.Button("Geprüftes neues Projekt erstellen" if new_project else "Geprüfte Auswahl übernehmen", variant="primary", elem_id=f"{prefix}-apply")
    result = gr.Textbox(label="Geprüfte Auswahl", lines=7, interactive=False, elem_id=f"{prefix}-result")

    if new_project:
        project_file=gr.File(label="Separates KI-Studio-Projekt herunterladen",elem_id="new-story-ai-download")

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

    if new_project:
        def bind_new(native,hero,style):
            from pathlib import Path
            import tempfile
            from .studio_new_project import new_story_project

            outputs=[review,checked,proposal_details,selected,entry,field,value,result,project_file]
            lock={"concurrency_id":"new-story-ai-review","concurrency_limit":1}

            def from_new_provider(request):
                from .ai_provider import generate_openai_operations
                try:
                    return (*shown(*generate_new_review(request,generate_openai_operations)),None)
                except (ValueError,TypeError) as error:
                    return (*cleared(f"Kein gültiger neuer Entwurf: {error}"),None)

            def from_new_import(response):
                try:
                    return (*shown(*start_new_review(response)),None)
                except (ValueError,TypeError) as error:
                    return (*cleared(f"Kein gültiger neuer Entwurf: {error}"),None)

            def edit_new(draft,index,key,new_value,old_details):
                return (*edit(draft,index,key,new_value,old_details),None)

            def verify_new(draft,indices):
                try:
                    candidate=check_new_selection(draft,indices)
                    return candidate,"NOCH NICHT ÜBERNOMMEN\n"+describe_changes(candidate.proposal),None
                except (ValueError,TypeError) as error:
                    return None,f"Auswahl nicht übernommen: {error}",None

            def create_new(draft,indices,candidate,current,copy_hero,copy_style):
                try:
                    accepted=checked_new_proposal(draft,indices,candidate)
                    raw=new_story_project(accepted.edit.story_json,current,copy_hero,copy_style)
                    path=Path(tempfile.mkdtemp(prefix="adventure-studio-ai-new-"))/"neues-ki-abenteuer.studio.json"
                    path.write_text(raw,encoding="utf-8")
                    return str(path),"Geprüftes separates KI-Projekt erstellt. Das geöffnete Projekt bleibt unverändert."
                except (ValueError,TypeError,OSError) as error:
                    return None,str(error)

            ai_button.click(from_new_provider,[ai_request],outputs,**lock)
            import_button.click(from_new_import,[imported_json],outputs,**lock)
            entry.input(fields,[review,entry],[field,value],**lock)
            field.input(read_field,[review,entry,field],[value],**lock)
            change.click(edit_new,[review,entry,field,value,proposal_details],[review,checked,proposal_details,result,project_file],**lock)
            selected.input(lambda: (None,None),None,[checked,project_file],**lock)
            verify.click(verify_new,[review,selected],[checked,result,project_file],**lock)
            discard.click(lambda: (*cleared("KI-Entwurf verworfen; geöffnetes Projekt unverändert."),None),None,outputs,**lock)
            apply.click(create_new,[review,selected,checked,native,hero,style],[project_file,result],**lock)
        return bind_new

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
