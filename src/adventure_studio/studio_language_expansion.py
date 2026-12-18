"""Incomplete authoring drafts never change the strict engine-ready language catalog."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re

from .localization import LanguageCatalog, LocalizedLine, canonical_catalog_json, validate_catalog


@dataclass(frozen=True)
class ExpansionLine:
    key: str
    source: str
    text: str


@dataclass(frozen=True)
class LanguageExpansion:
    language: str
    lines: tuple[ExpansionLine, ...] = ()


def language_expansion_origin(project_id, catalog):
    """Gradio can copy an attachment to a different cache path after opening."""
    return project_id, sha256(canonical_catalog_json(catalog).encode("utf-8")).hexdigest()


def _line_index(catalog: LanguageCatalog) -> dict[str, dict[str, str]]:
    validate_catalog(catalog)
    return {entry.id: dict(entry.translations) for entry in catalog.lines}


def _current_base_matches(catalog, current, lines):
    return bool(current) and lines.keys() == current.keys() and all(
        row[catalog.source_language] == current[key] for key, row in lines.items())


def expansion_base_is_current(catalog, current):
    return catalog is not None and _current_base_matches(catalog, current, _line_index(catalog))


def _require_current_base(catalog, current):
    lines = _line_index(catalog)
    if not _current_base_matches(catalog, current, lines):
        raise ValueError("Bitte zuerst den vorhandenen Katalog vervollständigen und geänderte Ausgangstexte prüfen.")
    return lines


def _validate_expansion(catalog, draft):
    if (not isinstance(draft.language, str) or not re.fullmatch(r"[a-z]{2}", draft.language)
            or draft.language in catalog.languages):
        raise ValueError("Bitte eine neue Zielsprache mit zweibuchstabigem Code wählen.")
    languages = tuple(sorted((catalog.source_language, draft.language)))
    if any(not isinstance(line, ExpansionLine) or any(
            not isinstance(value, str) or not value.strip() for value in (line.key, line.source, line.text))
            for line in draft.lines):
        raise ValueError("Der Sprachentwurf enthält einen ungültigen Eintrag.")
    # Use the same ID, text, length and control-character rules as the shipped catalog.
    validate_catalog(LanguageCatalog(catalog.source_language, languages, tuple(
        LocalizedLine(row.key, tuple((language, row.source if language == catalog.source_language else row.text)
                                    for language in languages)) for row in draft.lines)))


def begin_language_expansion(catalog, current, language):
    draft = LanguageExpansion(language)
    _validate_expansion(catalog, draft)
    _require_current_base(catalog, current)
    return draft


def update_expansion_line(catalog, current, draft, key, expected_source, text):
    _validate_expansion(catalog, draft)
    if not isinstance(key, str) or key not in current or current[key] != expected_source:
        raise ValueError("Der Ausgangstext hat sich geändert. Bitte den Texteintrag neu auswählen.")
    rows = {line.key: line for line in draft.lines}
    rows[key] = ExpansionLine(key, expected_source, text)
    updated = LanguageExpansion(draft.language, tuple(rows[key] for key in sorted(rows)))
    _validate_expansion(catalog, updated)
    return updated


def expansion_readiness(current, draft):
    """Report current, missing, changed and removed lines separately."""
    rows = {line.key: line for line in draft.lines}
    return {key: ("removed" if key not in current else "missing" if key not in rows
                  else "review" if rows[key].source != current[key] else "translated")
            for key in sorted(current.keys() | rows.keys())}


def finish_language_expansion(catalog, current, draft):
    _validate_expansion(catalog, draft)
    old = _require_current_base(catalog, current)
    states = expansion_readiness(current, draft)
    if any(states[key] != "translated" for key in current):
        raise ValueError("Bitte zuerst alle fehlenden oder geänderten Texte der neuen Sprache übersetzen.")
    added = {row.key: row.text for row in draft.lines if row.key in current}
    languages = tuple(sorted((*catalog.languages, draft.language)))
    result = LanguageCatalog(catalog.source_language, languages, tuple(
        LocalizedLine(key, tuple((language, added[key] if language == draft.language else old[key][language])
                                 for language in languages))
        for key in sorted(current)))
    validate_catalog(result)
    return result


def encode_language_expansion(catalog, draft):
    _validate_expansion(catalog, draft)
    return {"language": draft.language, "lines": [
        {"id": row.key, "source": row.source, "text": row.text}
        for row in sorted(draft.lines, key=lambda row: row.key)]}


def decode_language_expansion(catalog, data):
    # limit: resource: reject oversized input before allocating rows, matching the existing catalog bound.
    if (not isinstance(data, dict) or set(data) != {"language", "lines"}
            or not isinstance(data["lines"], list) or len(data["lines"]) > 2048
            or any(not isinstance(line, dict) or set(line) != {"id", "source", "text"}
                   for line in data["lines"])):
        raise ValueError("Ungültiger Entwurf für eine neue Sprache.")
    draft = LanguageExpansion(data["language"], tuple(
        ExpansionLine(line["id"], line["source"], line["text"]) for line in data["lines"]))
    _validate_expansion(catalog, draft)
    return LanguageExpansion(draft.language, tuple(sorted(draft.lines, key=lambda row: row.key)))

def require_no_language_expansion(draft):
    if draft is not None:
        raise ValueError("Die neue Zielsprache ist noch ein Entwurf. Bitte alle fehlenden Texte ergänzen und die Sprache aktivieren.")
