"""Normal Studio authoring operations over the existing story language catalog."""
from __future__ import annotations

from dataclasses import dataclass
import re

from .localization import LanguageCatalog, LocalizedLine, validate_catalog
from .scumm_project import GameDocument
from .story_document import parse_story_document
from .story_localization import source_matches_compiled, story_authoring_template, story_text_inventory


@dataclass(frozen=True)
class CatalogEditorRow:
    key: str
    source: str
    translations: tuple[tuple[str, str], ...]
    status: str



LANGUAGE_PAGE_SIZE = 15


def translation_page(row: CatalogEditorRow, page: int, draft=None):
    if not row.translations and type(page) is int and page == 0:
        return ()
    if type(page) is not int or not 0 <= page * LANGUAGE_PAGE_SIZE < len(row.translations):
        raise ValueError("Bitte eine gültige Sprachgruppe wählen.")
    start = page * LANGUAGE_PAGE_SIZE
    values = row.translations[start:start + LANGUAGE_PAGE_SIZE]
    return tuple((language, draft.get(language, saved) if draft is not None else saved)
                 for language, saved in values)


def stage_translation_page(row: CatalogEditorRow, page: int, draft, texts):
    visible = translation_page(row, page)
    if len(texts) < len(visible):
        raise ValueError("Bitte den Story-Text erneut auswählen.")
    return {**dict(row.translations), **draft,
            **{language: value for (language, _), value in zip(visible, texts)}}


def new_language_catalog(source: str, targets: tuple[str, ...]) -> LanguageCatalog:
    """Start an empty catalog without supplying fake translations."""
    if not isinstance(source, str) or not re.fullmatch(r"[a-z]{2}", source):
        raise ValueError("Für dieses SCUMM-Spiel einen zweibuchstabigen Quellsprachcode wählen.")
    if not targets or any(not isinstance(value, str) or not re.fullmatch(r"[a-z]{2}", value) for value in targets):
        raise ValueError("Mindestens eine Zielsprache mit zweibuchstabigem Code wählen.")
    if source in targets or len(set(targets)) != len(targets):
        raise ValueError("Quellsprache und Zielsprachen müssen verschieden sein.")
    catalog = LanguageCatalog(source, tuple(sorted((source, *targets))), ())
    validate_catalog(catalog)
    return catalog


def current_source_texts(document: GameDocument, story_raw: str | None = None) -> dict[str, str]:
    """Use authored Unicode where it still belongs to the compiled text ID."""
    compiled = story_text_inventory(document)
    if story_raw is None:
        return compiled
    # The source key in the template only labels the original story text.
    # It does not choose, generate or alter the project's language.
    template = story_authoring_template(parse_story_document(story_raw), "en")
    authored = {item["id"]: item["translations"]["en"] for item in template["lines"]}
    return {key: authored[key] if key in authored and source_matches_compiled(authored[key], text) else text
            for key, text in compiled.items()}


def catalog_editor_rows(catalog: LanguageCatalog, current: dict[str, str]) -> tuple[CatalogEditorRow, ...]:
    """Flag new, changed and removed source texts without deleting saved work."""
    validate_catalog(catalog)
    lines = {line.id: dict(line.translations) for line in catalog.lines}
    source = catalog.source_language
    rows = []
    for key in sorted(current.keys() | lines.keys()):
        existing = lines.get(key)
        if key not in current:
            status = "removed"
        elif existing is None:
            status = "missing"
        elif existing[source] != current[key]:
            status = "review"
        else:
            status = "translated"
        text = current[key] if key in current else existing[source]
        translations = tuple((language, existing.get(language, "") if existing else "")
                             for language in catalog.languages if language != source)
        rows.append(CatalogEditorRow(key, text, translations, status))
    return tuple(rows)


def put_catalog_entry(catalog: LanguageCatalog, current: dict[str, str], key: str,
                      expected_source: str, translations: dict[str, str]) -> LanguageCatalog:
    """Save one explicitly selected row, refusing to write stale story text."""
    validate_catalog(catalog)
    if not key or key not in current or current[key] != expected_source:
        raise ValueError("Der Ausgangstext hat sich geändert. Bitte den Texteintrag neu auswählen.")
    targets = set(catalog.languages) - {catalog.source_language}
    if set(translations) != targets or any(not isinstance(text, str) or not text.strip() for text in translations.values()):
        raise ValueError("Bitte für jede aktive Zielsprache eine Übersetzung eingeben.")
    changed = LocalizedLine(key, tuple((language, expected_source if language == catalog.source_language
                                        else translations[language]) for language in catalog.languages))
    leftover = tuple(item for item in catalog.lines if item.id != key)
    updated = LanguageCatalog(catalog.source_language, catalog.languages, (*leftover, changed))
    validate_catalog(updated)
    return updated


def remove_obsolete_catalog_entry(catalog: LanguageCatalog, current: dict[str, str],
                                  key: str, expected_source: str) -> LanguageCatalog:
    """Only explicit cleanup of a verified orphan can remove a saved translation."""
    validate_catalog(catalog)
    old = next((line for line in catalog.lines if line.id == key), None)
    if old is None or key in current or dict(old.translations)[catalog.source_language] != expected_source:
        raise ValueError("Nur bestätigte, nicht mehr vorhandene Story-Texte können hier entfernt werden.")
    return LanguageCatalog(catalog.source_language, catalog.languages,
                           tuple(item for item in catalog.lines if item.id != key))
