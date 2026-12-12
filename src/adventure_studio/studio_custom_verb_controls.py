"""Normal project controls for placing and naming an extra action."""
from dataclasses import replace
from html import escape

from .scumm_project import INTERACTION_SEQUENCE_CHOICES, canonical_json, parse_document
from .scumm_verb_presentation import SCREEN_VERBS, key_for_form, key_from_form
from .studio_sequences import remove_custom_verb, save_custom_verb, sequence_choices


def build_custom_verb_controls(gr):
    with gr.Group(elem_id="studio-custom-verbs"):
        gr.Markdown("### Eigene Spielaktionen\n"
                    "Eine zusätzliche Aktion anzeigen, zum Beispiel „Scannen“. "
                    "Die klassischen Aktionen bleiben erhalten. "
                    "Danach kannst du die neue Aktion im Interaktionsablauf eines Objekts wählen.")
        selected = gr.Dropdown(label="Eigene Spielaktion", choices=[("Neue Spielaktion", "")],
                               value="", interactive=True, elem_id="studio-custom-verb-select")
        with gr.Row():
            label = gr.Textbox(label="Beschriftung", elem_id="studio-custom-verb-label")
            key = gr.Textbox(label="Taste (optional)", elem_id="studio-custom-verb-key")
        with gr.Row():
            x = gr.Number(label="Position von links (X)", value=10, precision=0, elem_id="studio-custom-verb-x")
            y = gr.Number(label="Position von oben (Y)", value=192, precision=0, elem_id="studio-custom-verb-y")
        anchor = gr.Radio(label="Beschriftung am X-Punkt",
                          choices=[("Linke Kante", "left"), ("Mitte", "center")],
                          value="left", elem_id="studio-custom-verb-anchor")
        preview = gr.HTML(elem_id="studio-custom-verb-preview")
        with gr.Row():
            save = gr.Button("Spielaktion speichern", elem_id="studio-custom-verb-save")
            remove = gr.Button("Spielaktion entfernen", interactive=False, elem_id="studio-custom-verb-remove")
        report = gr.Textbox(label="Eigene Spielaktionen", interactive=False, elem_id="studio-custom-verb-status")
        loaded = gr.State("")

    with gr.Group(elem_id="studio-cursor-actions"):
        gr.Markdown("### Spielaktionen am Mauszeiger\n"
                    "Rechtsklick wechselt zur nächsten Aktion, Linksklick führt sie am Ziel aus. "
                    "Die Aktionsleiste bleibt nutzbar. Ohne Auswahl bleibt die klassische Bedienung unverändert.")
        cursor_order = gr.Dropdown(label="Aktionen in Auswahlreihenfolge", choices=[], multiselect=True,
                                  interactive=True, elem_id="studio-cursor-action-order")
        save_cursor = gr.Button("Zeiger-Aktionen speichern", elem_id="studio-cursor-action-save")
        cursor_report = gr.Textbox(label="Zeiger-Aktionen", interactive=False, elem_id="studio-cursor-action-status")

    def verb_list(raw):
        return parse_document(raw).custom_verbs if raw else ()

    def options(raw):
        return [("Neue Spielaktion", ""), *((verb.label, verb.id) for verb in verb_list(raw))]

    def interaction_options(raw, current):
        verbs = list(INTERACTION_SEQUENCE_CHOICES)
        verbs.extend((verb.label, verb.id) for verb in verb_list(raw))
        valid = {item[1] if isinstance(item, tuple) else item for item in verbs}
        return gr.update(choices=verbs, **({} if current in valid else {"value": "Open"}))

    def draft(raw, identifier):
        action = next((verb for verb in verb_list(raw) if verb.id == identifier), None)
        if action is None:
            return ("", "", 10, 192, "left", gr.update(interactive=False), "")
        return (action.label, key_for_form(action.key) or "", action.x, action.y,
                "center" if action.centered else "left", gr.update(interactive=True), action.id)

    def picture(raw, identifier, text, left, top, text_anchor):
        classic = [(10, 156, "Give"), (50, 156, "Pick up"), (100, 156, "Use"),
                   (10, 170, "Open"), (50, 170, "Look at"), (100, 170, "Push"),
                   (10, 184, "Close"), (50, 184, "Talk to"), (100, 184, "Pull")]
        labels = [*((xx, yy, caption, "start") for xx, yy, caption in classic),
                  *((verb.x, verb.y, verb.label, "middle" if verb.centered else "start")
                    for verb in verb_list(raw) if verb.id != identifier)]
        marks = [f'<text x="{xx}" y="{yy-144+7}" text-anchor="{align}" fill="#bbb">{escape(caption)}</text>'
                 for xx, yy, caption, align in labels]
        if (type(left) in (int, float) and type(top) in (int, float)
                and 0 <= left < 320 and 144 <= top < 200):
            align = "middle" if text_anchor == "center" else "start"
            marks.append(f'<text x="{left}" y="{top-144+7}" text-anchor="{align}" fill="#ffb982">'
                         f'{escape(text or "Eigene Aktion")}</text>')
        return ('<svg viewBox="0 0 320 56" role="img" aria-label="Positionsvorschau der Aktionsleiste" '
                'style="width:640px;max-width:100%;display:block">'
                '<rect width="320" height="56" fill="#243447"/>'
                '<path d="M151 0V56" stroke="#718195"/>'
                '<g font-size="7" font-family="monospace">' + "".join(marks) + '</g>'
                '<text x="202" y="26" fill="#818d9a" font-size="8">Inventarbereich</text></svg>')

    def bind(native, action, sequence):
        def cursor_choices(raw):
            document = parse_document(raw) if raw else None
            custom = document.custom_verbs if document else ()
            choices = [(label, name) for name, label in SCREEN_VERBS.items()]
            choices.extend((verb.label, verb.id) for verb in custom)
            return gr.update(choices=choices, value=list(document.cursor_action_order) if document else [])

        def store_cursor(raw, order):
            if not raw:
                raise gr.Error("Öffne zuerst ein Studio-Projekt.")
            if order is not None and not isinstance(order, list):
                raise gr.Error("Bitte Aktionen in der gewünschten Reihenfolge wählen.")
            try:
                result = canonical_json(replace(parse_document(raw), cursor_action_order=tuple(order or ())))
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return result, "Zeiger-Aktionen gespeichert." if order else "Klassische Bedienung wiederhergestellt."

        native.change(cursor_choices, [native], [cursor_order], queue=False, show_progress="hidden")
        save_cursor.click(store_cursor, [native, cursor_order], [native, cursor_report],
                          concurrency_id="native-step-editor", concurrency_limit=1)

        fields = [label, key, x, y, anchor, remove, loaded]

        def refresh(raw, current):
            # Refresh choices from the saved model, not an unsaved form.
            return gr.update(choices=options(raw)), interaction_options(raw, current)

        native.change(refresh, [native, action], [selected, action],
                      concurrency_id="native-step-editor", concurrency_limit=1, show_progress="hidden")
        selected.input(draft, [native, selected], fields, queue=False, show_progress="hidden")
        analysis_inputs = [native, selected, label, x, y, anchor]
        gr.on([native.change, selected.input, label.change, x.change, y.change, anchor.change], picture,
              analysis_inputs, [preview], queue=False, trigger_mode="always_last", show_progress="hidden")

        def published(raw, identifier, current, message):
            return (raw, gr.update(choices=options(raw), value=identifier), *draft(raw, identifier),
                    interaction_options(raw, current), gr.update(choices=sequence_choices(raw)), message)

        def store(raw, identifier, context, name, left, top, shortcut, text_anchor, current):
            if not raw:
                raise gr.Error("Öffne zuerst ein Studio-Projekt.")
            if (identifier or "") != context:
                raise gr.Error("Bitte warten, bis die gewählte Spielaktion geladen ist.")
            try:
                if text_anchor not in ("left", "center"):
                    raise ValueError("Für die Textposition linke Kante oder Mitte wählen.")
                result, keep = save_custom_verb(raw, identifier or None, name, left, top,
                                                key_from_form(shortcut), centered=text_anchor == "center")
                return published(result, keep, current, f"Spielaktion gespeichert: {name}.")
            except ValueError as error:
                raise gr.Error(str(error)) from error

        def delete(raw, identifier, context, current):
            if not raw or not identifier or identifier != context:
                raise gr.Error("Bitte zuerst eine vorhandene Spielaktion öffnen.")
            try:
                result = remove_custom_verb(raw, identifier)
                return published(result, "", current, "Spielaktion entfernt.")
            except ValueError as error:
                raise gr.Error(str(error)) from error

        outputs = [native, selected, *fields, action, sequence, report]
        save.click(store, [native, selected, loaded, label, x, y, key, anchor, action], outputs,
                   concurrency_id="native-step-editor", concurrency_limit=1)
        remove.click(delete, [native, selected, loaded, action], outputs,
                     concurrency_id="native-step-editor", concurrency_limit=1)

    return bind
