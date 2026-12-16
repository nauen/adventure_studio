"""Controls for completing one new target language without replacing translations."""
from .studio_language_expansion import (
    begin_language_expansion, expansion_base_is_current, expansion_readiness, finish_language_expansion,
    language_expansion_origin, update_expansion_line,
)


def build_language_expansion_controls(gr, common_languages):
    with gr.Row(visible=False) as start_bar:
        target = gr.Dropdown(label="Neue Zielsprache", choices=common_languages, allow_custom_value=True,
                             elem_id="studio-language-expansion-target")
        start = gr.Button("Zielsprache hinzufügen", elem_id="studio-language-expansion-start")
    with gr.Group(visible=False) as panel:
        summary = gr.Textbox(label="Neue Sprache: Stand", interactive=False,
                             elem_id="studio-language-expansion-summary")
        line = gr.Dropdown(label="Text für neue Sprache", allow_custom_value=True,
                           elem_id="studio-language-expansion-line")
        original = gr.Textbox(label="Ausgangstext", interactive=False,
                              elem_id="studio-language-expansion-original")
        text = gr.Textbox(label="Übersetzung für die neue Sprache", lines=2, interactive=False,
                          elem_id="studio-language-expansion-text")
        with gr.Row():
            save = gr.Button("Übersetzung im Entwurf speichern", elem_id="studio-language-expansion-save")
            finish = gr.Button("Neue Sprache aktivieren", elem_id="studio-language-expansion-finish")
        with gr.Accordion("Neuen Sprachentwurf verwerfen", open=False):
            gr.Markdown("Nur die noch nicht aktivierte Sprache wird verworfen. Der bisherige Katalog bleibt unverändert.")
            confirm = gr.Checkbox(label="Nur diesen neuen Entwurf verwerfen",
                                  elem_id="studio-language-expansion-discard-confirm")
            discard = gr.Button("Sprachentwurf verwerfen", elem_id="studio-language-expansion-discard")
    report = gr.Textbox(label="Status der neuen Sprache", interactive=False,
                        elem_id="studio-language-expansion-report")
    snapshot = gr.State(None)
    outputs = [start_bar, panel, summary, line, finish, original, text, save, confirm, snapshot, report]

    def empty_selection():
        return "", gr.update(value="", interactive=False), gr.update(interactive=False), False, None

    def layout(current, draft, path, linked, catalog=None, *, key=None, refresh=False):
        if not path or not linked:
            return (gr.update(visible=False), gr.update(visible=False), "",
                    gr.update(choices=[], value=None), gr.update(interactive=False))
        if draft is None:
            return (gr.update(visible=True), gr.update(visible=False), "",
                    gr.update(choices=[], value=None), gr.update(interactive=False))
        states = expansion_readiness(current, draft)
        counts = {status: sum(value == status for value in states.values())
                  for status in ("translated", "missing", "review", "removed")}
        tags = {"translated": "übersetzt", "missing": "fehlt", "review": "prüfen"}
        choices = [(f"{item} · {current[item][:64]} ({tags[states[item]]})", item) for item in sorted(current)]
        caption = (f"{draft.language} · {counts['translated']} übersetzt · {counts['missing']} fehlen · "
                   f"{counts['review']} prüfen · {counts['removed']} entfallen")
        base_ready = expansion_base_is_current(catalog, current)
        if not base_ready:
            caption += " · Bestehende Übersetzungen prüfen"
        selection = {} if refresh else {"value": key}
        return (gr.update(visible=False), gr.update(visible=True), caption,
                gr.update(choices=choices, **selection),
                gr.update(interactive=base_ready and not (counts["missing"] or counts["review"])))

    def position(document, current, draft, origin, key):
        if not draft or key not in current:
            return empty_selection()
        existing = next((row for row in draft.lines if row.key == key), None)
        return (current[key], gr.update(value=existing.text if existing else "", interactive=True),
                gr.update(interactive=True), False,
                (origin, document.id, draft.language, key, current[key], existing))

    def bind(story, native, linked, catalog_file, state, owner, inputs, write_catalog):
        shared = [story, native, linked, catalog_file, state, owner]

        def context(story_raw, native_raw, linked_raw, path, draft, origin):
            document, current, catalog = inputs(story_raw, native_raw, linked_raw, path)
            if not linked_raw or not path or catalog is None:
                raise ValueError("Bitte zuerst ein gemeinsames Studio-Projekt mit einem Sprachkatalog öffnen.")
            if draft is not None and origin != language_expansion_origin(document.id, catalog):
                raise ValueError("Der Sprachentwurf gehört zum zuvor geöffneten Katalog. Bitte dieses Projekt erneut öffnen.")
            return document, current, catalog

        def update_view(story_raw, native_raw, linked_raw, path, draft, origin):
            try:
                _, current, catalog = context(story_raw, native_raw, linked_raw, path, draft, origin)
                return layout(current, draft, path, linked_raw, catalog, refresh=True)
            except (OSError, ValueError):
                return layout({}, None, None, False)

        gr.on([story.change, native.change, linked.change, catalog_file.change],
              update_view, shared, outputs[:5], show_progress="hidden", trigger_mode="always_last",
              concurrency_id="language-editor", concurrency_limit=1)

        def begin_expansion(story_raw, native_raw, linked_raw, path, draft, origin, language):
            try:
                document, current, catalog = context(story_raw, native_raw, linked_raw, path, draft, origin)
                if draft is not None:
                    raise ValueError("Bitte zuerst den offenen Sprachentwurf abschließen.")
                draft = begin_language_expansion(catalog, current, language)
                return (draft, language_expansion_origin(document.id, catalog), gr.update(interactive=False),
                        *layout(current, draft, path, linked_raw, catalog), *empty_selection(),
                        "Neue Sprache als Entwurf angelegt. Der Spieleexport bleibt bis zur Aktivierung gesperrt.")
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        def choose_expansion_line(story_raw, native_raw, linked_raw, path, draft, origin, key, shown=None):
            try:
                document, current, _ = context(story_raw, native_raw, linked_raw, path, draft, origin)
                selected = position(document, current, draft, origin, key)
                if shown is not None and shown == selected[-1]:
                    # A repeat of the same selection must not overwrite text
                    # which the author may already be typing into its field.
                    return tuple(gr.skip() for _ in selected)
                return selected
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        def save_expansion_line(story_raw, native_raw, linked_raw, path, draft, origin, key, shown, value):
            try:
                document, current, catalog = context(story_raw, native_raw, linked_raw, path, draft, origin)
                if draft is None or shown is None or key not in (None, shown[3]):
                    raise ValueError("Bitte den Texteintrag neu auswählen.")
                actual = position(document, current, draft, origin, shown[3])[-1]
                if shown != actual:
                    raise ValueError("Der Eintrag hat sich geändert. Bitte den Texteintrag neu auswählen.")
                draft = update_expansion_line(catalog, current, draft, shown[3], shown[4], value)
                return (draft, *layout(current, draft, path, linked_raw, catalog),
                        *empty_selection(), "Übersetzung im Entwurf gespeichert.")
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        def activate_expansion(story_raw, native_raw, linked_raw, path, draft, origin, *, discard_confirmed=False):
            try:
                document, current, catalog = context(story_raw, native_raw, linked_raw, path, draft, origin)
                if draft is None:
                    raise ValueError("Es gibt keinen offenen Sprachentwurf.")
                if not discard_confirmed:
                    catalog = finish_language_expansion(catalog, current, draft)
                    path = write_catalog(catalog)
                status = ("Sprachentwurf verworfen; bestehender Katalog unverändert." if discard_confirmed
                          else "Neue Sprache aktiviert. Der vollständige Katalog ist für den Spieleexport bereit.")
                return (None, None, gr.update(value=path, interactive=True),
                        *layout(current, None, path, linked_raw), *empty_selection(), status)
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        def discard_expansion(story_raw, native_raw, linked_raw, path, draft, origin, confirmed):
            if not confirmed:
                raise gr.Error("Bitte das Verwerfen des neuen Sprachentwurfs bestätigen.")
            return activate_expansion(story_raw, native_raw, linked_raw, path, draft, origin, discard_confirmed=True)

        write_outputs = [state, owner, catalog_file, *outputs]
        start.click(begin_expansion, [*shared, target], write_outputs, concurrency_id="language-editor", concurrency_limit=1)
        line.input(choose_expansion_line, [*shared, line, snapshot], outputs[5:10], show_progress="hidden",
                   concurrency_id="language-editor", concurrency_limit=1)
        save.click(save_expansion_line, [*shared, line, snapshot, text], [state, *outputs],
                   concurrency_id="language-editor", concurrency_limit=1)
        finish.click(activate_expansion, shared, write_outputs, concurrency_id="language-editor", concurrency_limit=1)
        discard.click(discard_expansion, [*shared, confirm], write_outputs, concurrency_id="language-editor", concurrency_limit=1)

        def on_project_load(story_raw, native_raw, path, draft, origin):
            view = update_view(story_raw, native_raw, True, path, draft, origin)
            return (*view, *empty_selection(),
                    "Sprachentwurf wieder geöffnet. Der Spieleexport bleibt bis zur Aktivierung gesperrt." if draft else "")

        return on_project_load, outputs

    return bind
