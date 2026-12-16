"""Visual story translations, using the same catalog as Studio save and export."""
from pathlib import Path
from tempfile import mkdtemp

from .localization import canonical_catalog_json, parse_catalog
from .scumm_project import parse_document
from .studio_language_catalog import (
    catalog_editor_rows, current_source_texts, new_language_catalog,
    put_catalog_entry, remove_obsolete_catalog_entry,
    LANGUAGE_PAGE_SIZE, stage_translation_page, translation_page,
)
from .studio_sequences import compose_story_project
from .studio_language_expansion import language_expansion_origin
from .studio_language_expansion_controls import build_language_expansion_controls

COMMON_LANGUAGES = (
    ("Deutsch", "de"), ("Englisch", "en"), ("Französisch", "fr"), ("Italienisch", "it"),
    ("Japanisch", "ja"), ("Niederländisch", "nl"), ("Polnisch", "pl"), ("Portugiesisch", "pt"),
    ("Schwedisch", "sv"), ("Spanisch", "es"), ("Tschechisch", "cs"), ("Ukrainisch", "uk"),
)
FILTERS = (("Alle", "all"), ("Fehlende Übersetzungen", "missing"),
           ("Ausgangstext geändert", "review"), ("Nicht mehr in der Story", "removed"),
           ("Übersetzt", "translated"))
STATUS = {"missing": "fehlt", "review": "prüfen", "removed": "entfallen", "translated": "übersetzt"}


def build_language_catalog_controls(gr):
    with gr.Group(elem_id="studio-language-editor"):
        gr.Markdown("### Spielübersetzungen\n"
                    "Story-Texte und übersetzbare Aktionsnamen direkt bearbeiten. "
                    "Die Übersetzungen bleiben im gemeinsamen Projekt.")
        with gr.Row() as setup:
            source = gr.Dropdown(label="Quellsprache", choices=COMMON_LANGUAGES,
                                 allow_custom_value=True, value="de", elem_id="studio-language-source")
            targets = gr.Dropdown(label="Zielsprachen", choices=COMMON_LANGUAGES, multiselect=True,
                                  allow_custom_value=True, elem_id="studio-language-targets")
            create = gr.Button("Sprachkatalog beginnen", elem_id="studio-language-create")
        with gr.Group(visible=False) as edit:
            summary = gr.Textbox(label="Übersetzungsstand", interactive=False, elem_id="studio-language-summary")
            with gr.Row():
                status_filter = gr.Dropdown(label="Texte anzeigen", choices=FILTERS, value="all",
                                            elem_id="studio-language-filter")
                # Gradio can preload visible choices from the project response
                # while server preprocessing still has the empty initial list.
                # Callbacks validate the selected key against the current catalog.
                pick = gr.Dropdown(label="Story-Text", allow_custom_value=True, elem_id="studio-language-line")
            original = gr.Textbox(label="Ausgangstext", interactive=False, elem_id="studio-language-original")
            language_page = gr.Dropdown(label="Zielsprachen", visible=False, allow_custom_value=True,
                                        elem_id="studio-language-page")
            translations = [gr.Textbox(label=f"Übersetzung {i + 1}", visible=False,
                                       elem_id=f"studio-language-translation-{i + 1}")
                            for i in range(LANGUAGE_PAGE_SIZE)]
            with gr.Row():
                save = gr.Button("Übersetzungen dieser Zeile übernehmen", elem_id="studio-language-save")
                remove = gr.Button("Entfallenen Text aus dem Katalog entfernen", visible=False,
                                   elem_id="studio-language-remove")
        report = gr.Textbox(label="Katalogstatus", interactive=False, elem_id="studio-language-report")
        selected = gr.State(None)
        bind_expansion = build_language_expansion_controls(gr, COMMON_LANGUAGES)

    def inputs(story_raw, native_raw, linked, path):
        if linked:
            document = parse_document(compose_story_project(story_raw, native_raw))
        elif native_raw:
            document = parse_document(native_raw)
        elif story_raw:
            document = parse_document(compose_story_project(story_raw))
            linked = True
        else:
            raise ValueError("Bitte zuerst ein Studio-Projekt öffnen.")
        current = current_source_texts(document, story_raw if linked else None)
        catalog = parse_catalog(Path(path).read_text(encoding="utf-8")) if path else None
        return document, current, catalog

    def option_label(document, row):
        key = row.key.split(".")
        room_id = key[1] if key[0] == "room" and len(key) > 1 else None
        room = next((item for item in document.rooms if item.name.lower() == room_id), None)
        title = room.name if room is not None else room_id or "Spielaktion"
        if room is not None and len(key) >= 5 and key[2] == "object":
            obj = next((item for item in room.hotspots if item.id.lower() == key[3]), None)
            category = {"label": "Name", "description": "Beschreibung", "locked": "Sperrmeldung",
                        "talk": "Dialog"}.get(key[4], "Text")
            title += f" · {(obj.label or obj.id) if obj else key[3]}: {category}"
        elif len(key) >= 3 and key[2] == "goal":
            title += " · Zieltext"
        preview = row.source[:86] + ("…" if len(row.source) > 86 else "")
        return f"{title} · {preview} ({STATUS[row.status]})"


    def list_view(document, rows, mode, **selection):
        options = [(option_label(document, row), row.key) for row in rows
                   if mode in ("all", row.status)]
        return gr.update(choices=options, **selection)

    def locations(rows):
        totals = {status: sum(row.status == status for row in rows) for status in STATUS}
        return (f"{totals['translated']} übersetzt · {totals['missing']} fehlen · "
                f"{totals['review']} prüfen · {totals['removed']} entfallen")

    def field_view(row, token=None, page=0, draft=None):
        draft = draft or {}
        languages = {value: label for label, value in COMMON_LANGUAGES}
        values = translation_page(row, page, draft) if row else ()
        options = []
        if row:
            for index in range(0, len(row.translations), LANGUAGE_PAGE_SIZE):
                group = index // LANGUAGE_PAGE_SIZE
                codes = [language for language, _ in translation_page(row, group)]
                first, last = codes[0], codes[-1]
                label = languages.get(first, first)
                if first != last:
                    label += " bis " + languages.get(last, last)
                options.append((label, str(group)))
        fields = [gr.update(label=f"Übersetzung: {languages.get(values[i][0], values[i][0])}",
                            value=values[i][1], visible=True, interactive=row.status != "removed")
                  if i < len(values) else gr.update(value="", visible=False) for i in range(LANGUAGE_PAGE_SIZE)]
        return (row.source if row else "", (token, row, page, draft) if row else None,
                gr.update(interactive=row is not None and row.status != "removed"),
                gr.update(visible=row is not None and row.status == "removed"),
                gr.update(choices=options, value=str(page) if options else None, visible=len(options) > 1),
                *fields)

    def write_catalog(catalog):
        path = Path(mkdtemp(prefix="adventure-studio-language-edit-")) / "language-catalog.json"
        path.write_text(canonical_catalog_json(catalog), encoding="utf-8")
        return str(path)

    def bind(story, native, linked, catalog_file, expansion, owner):
        shared = [story, native, linked, catalog_file]
        open_expansion, expansion_outputs = bind_expansion(
            *shared, expansion, owner, inputs, write_catalog)
        form_outputs = [original, selected, save, remove, language_page, *translations]

        def refresh(story_raw, native_raw, linked_raw, path, mode):
            if not path:
                return gr.update(visible=True), gr.update(visible=False), "", gr.update(choices=[], value=None)
            try:
                document, current, catalog = inputs(story_raw, native_raw, linked_raw, path)
                rows = catalog_editor_rows(catalog, current)
                return gr.update(visible=False), gr.update(visible=True), locations(rows), list_view(document, rows, mode)
            except (OSError, ValueError):
                return gr.update(visible=False), gr.update(visible=False), "", gr.update(choices=[], value=None)

        gr.on([story.change, native.change, linked.change, catalog_file.change, expansion.change],
              refresh, [*shared, status_filter], [setup, edit, summary, pick],
              trigger_mode="always_last", show_progress="hidden")

        def filter_rows(story_raw, native_raw, linked_raw, path, mode):
            document, current, catalog = inputs(story_raw, native_raw, linked_raw, path)
            return list_view(document, catalog_editor_rows(catalog, current), mode, value=None), *field_view(None)

        status_filter.input(filter_rows, [*shared, status_filter], [pick, *form_outputs], show_progress="hidden")

        def choose(story_raw, native_raw, linked_raw, path, key):
            document, current, catalog = inputs(story_raw, native_raw, linked_raw, path)
            row = next((value for value in catalog_editor_rows(catalog, current) if value.key == key), None)
            return field_view(row, (document.id, path))

        pick.input(choose, [*shared, pick], form_outputs, show_progress="hidden",
                   concurrency_id="language-editor", concurrency_limit=1)

        def selected_catalog_row(document, current, catalog, path, key, snapshot):
            # The rendered form owns the draft. A choices refresh can clear
            # Gradio's picker value without removing the current row's fields.
            if snapshot is not None:
                token, shown = snapshot[:2]
                if token == (document.id, path) and key in (None, shown.key):
                    current_row = next((row for row in catalog_editor_rows(catalog, current)
                                        if row.key == shown.key), None)
                    if current_row == shown:
                        return current_row
            raise ValueError("Der Eintrag hat sich geändert. Bitte den Story-Text erneut auswählen.")

        def switch_page(story_raw, native_raw, linked_raw, path, key, snapshot, group, *texts):
            try:
                document, current, catalog = inputs(story_raw, native_raw, linked_raw, path)
                row = selected_catalog_row(document, current, catalog, path, key, snapshot)
                _, _, page, draft = snapshot
                destination = int(group)
                # Repeated input events can still carry the previous page's fields.
                if page == destination:
                    return (gr.skip(),) * len(form_outputs)
                return field_view(row, (document.id, path), destination,
                                  stage_translation_page(row, page, draft, texts))
            except (OSError, ValueError, TypeError) as error:
                raise gr.Error(str(error)) from error

        language_page.input(switch_page, [*shared, pick, selected, language_page, *translations], form_outputs,
                            concurrency_id="language-editor", concurrency_limit=1)

        def start(story_raw, native_raw, linked_raw, path, from_language, to_languages):
            try:
                if path:
                    raise ValueError("Dieses Projekt hat bereits einen Sprachkatalog.")
                inputs(story_raw, native_raw, linked_raw, path)
                first = new_language_catalog(from_language, tuple(to_languages or ()))
                return write_catalog(first), "Sprachkatalog begonnen."
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        create.click(start, [*shared, source, targets], [catalog_file, report],
                     concurrency_id="language-editor", concurrency_limit=1)

        def edit_entry(story_raw, native_raw, linked_raw, path, draft_expansion, current_owner, mode,
                       key, snapshot, *texts, delete=False):
            try:
                document, current, catalog = inputs(story_raw, native_raw, linked_raw, path)
                if draft_expansion is not None and (
                        not linked_raw or catalog is None
                        or current_owner != language_expansion_origin(document.id, catalog)):
                    raise ValueError("Der Sprachentwurf gehört zum zuvor geöffneten Katalog. Bitte dieses Projekt erneut öffnen.")
                row = selected_catalog_row(document, current, catalog, path, key, snapshot)
                key = row.key
                if delete:
                    catalog = remove_obsolete_catalog_entry(catalog, current, key, row.source)
                else:
                    _, _, page, draft = snapshot
                    values = stage_translation_page(row, page, draft, texts)
                    catalog = put_catalog_entry(catalog, current, key, row.source, values)
                rows = catalog_editor_rows(catalog, current)
                row = next((value for value in rows if value.key == key and mode in ("all", value.status)), None)
                updated_path = write_catalog(catalog)
                # Keep the same draft; only rebind its owner to this validated edit.
                updated_owner = (language_expansion_origin(document.id, catalog)
                                 if draft_expansion is not None else None)
                return (gr.update(value=updated_path, interactive=draft_expansion is None), updated_owner, locations(rows),
                        list_view(document, rows, mode, value=row.key if row else None),
                        *field_view(row, (document.id, updated_path), snapshot[2]),
                        "Entfallenen Eintrag entfernt." if delete else "Übersetzungen übernommen.")
            except (OSError, ValueError) as error:
                raise gr.Error(str(error)) from error

        outputs = [catalog_file, owner, summary, pick, *form_outputs, report]
        save.click(edit_entry, [*shared, expansion, owner, status_filter, pick, selected, *translations], outputs,
                   concurrency_id="language-editor", concurrency_limit=1)
        remove.click(lambda *args: edit_entry(*args, delete=True), [*shared, expansion, owner, status_filter, pick, selected], outputs,
                     concurrency_id="language-editor", concurrency_limit=1)

        def on_project_load(story_raw, native_raw, path, draft, origin):
            return (*refresh(story_raw, native_raw, True, path, "all"),
                    gr.update(value="all"), *field_view(None), *open_expansion(story_raw, native_raw, path, draft, origin))

        return on_project_load, [setup, edit, summary, pick, status_filter, *form_outputs, *expansion_outputs]

    return bind
