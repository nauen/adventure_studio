"""Normal project controls for placing and naming an extra action."""
from dataclasses import replace
from html import escape
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp

from .localization import canonical_catalog_json, parse_catalog
from .scumm_custom_verbs import action_label_key
from .story_localization import put_action_label

from .scumm_project import INTERACTION_SEQUENCE_CHOICES, canonical_json, parse_document
from .scumm_verb_presentation import (SCREEN_VERBS, CLASSIC_ACTION_NAMES, GERMAN_CLASSIC_ACTION_NAMES,
                                     classic_action_names, key_for_form, key_from_form)
from .studio_sequences import remove_custom_verb, save_custom_verb, sequence_choices


def build_custom_verb_controls(gr):
    with gr.Accordion("Klassische Aktionsleiste: Startbeschriftungen", open=False,
                      elem_id="studio-classic-actions"):
        gr.Markdown("Die neun sichtbaren Aktionen und Geh-zu werden beim Spielstart "
                    "beschriftet. Kurze Namen für die feste 320-Pixel-Leiste verwenden. "
                    "Die klassische Menüschrift unterstützt ASCII (ae, oe, ue); "
                    "spätere Aktionsänderungen bleiben erhalten.")
        with gr.Row():
            load_names = gr.Button("Gespeicherte Beschriftungen laden", elem_id="studio-classic-load")
            german_names = gr.Button("Deutsche Kurzbeschriftungen", elem_id="studio-classic-german")
            default_names = gr.Button("Englische Standardbeschriftungen", elem_id="studio-classic-default")
        names = {}
        for group in (("Give", "PickUp", "Use"), ("Open", "LookAt", "Push"), ("Close", "TalkTo", "Pull"),
                      ("WalkTo",)):
            with gr.Row():
                for verb in group:
                    names[verb] = gr.Textbox(label=SCREEN_VERBS.get(verb, "Gehen (Aktionszeile)"),
                                             value=CLASSIC_ACTION_NAMES[verb], elem_id="classic-action-" + verb)
        save_classic = gr.Button("Startbeschriftungen übernehmen", variant="primary",
                                 elem_id="studio-classic-save")
        classic_report = gr.Textbox(label="Gespeicherte Aktionsleiste", interactive=False,
                                    value="Beschriftungen laden oder Vorlage wählen.",
                                    elem_id="studio-classic-status")
        classic_loaded = gr.State("")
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
        multilingual = gr.Checkbox(label="Beschriftung je Spielsprache", visible=False,
                                   elem_id="studio-custom-verb-multilingual")
        translated = gr.Dataframe(headers=["Sprache", "Beschriftung"], static_columns=[0],
                                  column_count=2, datatype="str", type="array",
                                  interactive=True, visible=False, label="Übersetzte Beschriftungen",
                                  elem_id="studio-custom-verb-translations")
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
        actual = classic_action_names(parse_document(raw).classic_action_labels if raw else ())
        names_by_default = {default: actual[verb] for verb, default in CLASSIC_ACTION_NAMES.items()}
        labels = [*((xx, yy, names_by_default[caption], "start") for xx, yy, caption in classic),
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

    def bind(native, action, sequence, translation_file):
        classic_fields = list(names.values())

        def classic_context(raw):
            if not raw:
                raise gr.Error("Öffne zuerst ein Studio-Projekt.")
            return sha256(raw.encode("utf-8")).hexdigest()

        def load_classic(raw, preset=None):
            context = classic_context(raw)
            values = classic_action_names(parse_document(raw).classic_action_labels) if preset is None else preset
            status = "Gespeicherte Beschriftungen geladen." if preset is None else "Vorlage geladen. Noch nicht gespeichert."
            return (*[values[verb] for verb in names], context, status)

        def store_classic(raw, context, *values):
            if classic_context(raw) != context:
                raise gr.Error("Bitte Beschriftungen für das aktuelle Projekt erneut laden.")
            # Keep the legacy project unchanged when all original names are used.
            overrides = tuple((verb, value.strip()) for verb, value in zip(names, values)
                              if value.strip() != CLASSIC_ACTION_NAMES[verb])
            try:
                result = canonical_json(replace(parse_document(raw), classic_action_labels=overrides))
            except ValueError as error:
                raise gr.Error(str(error)) from error
            return result, *[value.strip() for value in values], classic_context(result), "Startbeschriftungen gespeichert."

        # A project refresh can arrive after a preset click. Only explicit loads
        # and edits publish this draft; the context guard protects project changes.
        classic_outputs = [*classic_fields, classic_loaded, classic_report]
        load_names.click(load_classic, [native], classic_outputs,
                         concurrency_id="native-step-editor", concurrency_limit=1)
        german_names.click(lambda raw: load_classic(raw, GERMAN_CLASSIC_ACTION_NAMES),
                           [native], classic_outputs, concurrency_id="native-step-editor", concurrency_limit=1)
        default_names.click(lambda raw: load_classic(raw, CLASSIC_ACTION_NAMES),
                            [native], classic_outputs, concurrency_id="native-step-editor", concurrency_limit=1)
        save_classic.click(store_classic, [native, classic_loaded, *classic_fields], [native, *classic_outputs],
                           concurrency_id="native-step-editor", concurrency_limit=1)
        def read_catalog(path):
            return parse_catalog(Path(path).read_text(encoding="utf-8")) if path else None

        def translation_form(raw, identifier, path, enabled=None):
            try:
                catalog = read_catalog(path)
            except (OSError, ValueError):
                return gr.update(value=False, visible=False), gr.update(value=[], visible=False)
            available = catalog is not None and len(catalog.languages) > 1
            item = next((verb for verb in verb_list(raw) if verb.id == identifier), None)
            key = item.catalog_key if item is not None else None
            wanted = available and (bool(key) if enabled is None else enabled)
            line = next((line for line in catalog.lines if line.id == key), None) if wanted else None
            texts = dict(line.translations) if line is not None else {}
            rows = ([[language, texts.get(language, "")] for language in catalog.languages
                     if language != catalog.source_language] if wanted else [])
            return (gr.update(value=wanted, visible=available),
                    gr.update(value=rows, visible=wanted))

        def edited_catalog(catalog, verb, rows):
            if not isinstance(rows, (list, tuple)) or any(not isinstance(row, (list, tuple)) or
                    len(row) != 2 or not isinstance(row[0], str) or not isinstance(row[1], str)
                    or not row[1].strip() for row in rows):
                raise ValueError("Bitte jede Spielsprache mit einer Beschriftung ausfüllen.")
            translations = dict(rows)
            if len(translations) != len(rows):
                raise ValueError("Bitte jede Spielsprache nur einmal beschriften.")
            return put_action_label(catalog, verb, translations)

        def catalogue_file(catalog):
            path = Path(mkdtemp(prefix="studio-action-languages-")) / "language-catalog.json"
            path.write_text(canonical_catalog_json(catalog), encoding="utf-8")
            return str(path)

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
        gr.on([selected.input, translation_file.change], translation_form,
              [native, selected, translation_file], [multilingual, translated],
              queue=False, show_progress="hidden")
        multilingual.input(translation_form, [native, selected, translation_file, multilingual],
                           [multilingual, translated], queue=False, show_progress="hidden")
        analysis_inputs = [native, selected, label, x, y, anchor]
        gr.on([native.change, selected.input, label.change, x.change, y.change, anchor.change], picture,
              analysis_inputs, [preview], queue=False, trigger_mode="always_last", show_progress="hidden")

        def published(raw, identifier, current, message, new_catalog=None):
            return (raw, gr.update(choices=options(raw), value=identifier), *draft(raw, identifier),
                    interaction_options(raw, current), gr.update(choices=sequence_choices(raw)), message,
                    new_catalog if new_catalog is not None else gr.skip())

        def store(raw, identifier, context, name, left, top, shortcut, text_anchor, current,
                  path=None, enabled=False, rows=()):
            if not raw:
                raise gr.Error("Öffne zuerst ein Studio-Projekt.")
            if (identifier or "") != context:
                raise gr.Error("Bitte warten, bis die gewählte Spielaktion geladen ist.")
            try:
                if text_anchor not in ("left", "center"):
                    raise ValueError("Für die Textposition linke Kante oder Mitte wählen.")
                result, keep = save_custom_verb(raw, identifier or None, name, left, top,
                                                key_from_form(shortcut), centered=text_anchor == "center")
                old = next((verb for verb in verb_list(raw) if verb.id == keep), None)
                was_localized = old is not None and old.catalog_key is not None
                new_catalog = None
                if enabled or was_localized:
                    if not path:
                        raise ValueError("Bitte zuerst den Sprachkatalog des Spiels öffnen.")
                    catalog = read_catalog(path)
                    bound = action_label_key(keep) if enabled else None
                    if enabled and len(catalog.languages) < 2:
                        raise ValueError("Für übersetzte Beschriftungen mehrere Spielsprachen wählen.")
                    updated, _ = save_custom_verb(result, keep, name, left, top,
                                                  key_from_form(shortcut), centered=text_anchor == "center",
                                                  catalog_key=bound)
                    verb = next(item for item in verb_list(updated) if item.id == keep)
                    catalog = edited_catalog(catalog, verb, rows) if enabled else put_action_label(catalog, verb, {})
                    result, new_catalog = updated, catalogue_file(catalog)
                return published(result, keep, current, f"Spielaktion gespeichert: {name}.", new_catalog)
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        def delete(raw, identifier, context, current, path=None):
            if not raw or not identifier or identifier != context:
                raise gr.Error("Bitte zuerst eine vorhandene Spielaktion öffnen.")
            try:
                result = remove_custom_verb(raw, identifier)
                old = next(item for item in verb_list(raw) if item.id == identifier)
                new_catalog = None
                if old.catalog_key is not None:
                    if not path:
                        raise ValueError("Bitte zuerst den Sprachkatalog der Spielaktion öffnen.")
                    catalog = put_action_label(read_catalog(path), replace(old, catalog_key=None), {})
                    new_catalog = catalogue_file(catalog)
                return published(result, "", current, "Spielaktion entfernt.", new_catalog)
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        outputs = [native, selected, *fields, action, sequence, report, translation_file]
        save.click(store, [native, selected, loaded, label, x, y, key, anchor, action,
                           translation_file, multilingual, translated], outputs,
                   concurrency_id="native-step-editor", concurrency_limit=1)
        remove.click(delete, [native, selected, loaded, action, translation_file], outputs,
                     concurrency_id="native-step-editor", concurrency_limit=1)

    return bind
