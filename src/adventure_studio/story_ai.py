"""Untrusted natural-language proposal boundary; never generates game code."""

from __future__ import annotations

import json
from dataclasses import fields, replace
from collections.abc import Callable

from .story import (AssetRef, Chapter, Character, Dialogue, DialogueChoice,
                    DialogueNode, Item, Placement, Puzzle, Recipe, Scene)
from .story_changes import PutEntity, edit_story
from .story_ai_local_image import LocalObjectImage
from .story_document import canonical_story_json, parse_story_document
from .story_protocol import parse_operations
from .studio_service import StudioEdit, StudioProposal, export_warning, prepare_proposal


SYSTEM_INSTRUCTIONS = """Du bist die Story-Regie für ein SCUMM-v6-Adventure.
Antworte ausschließlich als JSON-Objekt mit dem Schlüssel 'operations' (Liste).
Jede Operation ist entweder:
{'op':'put','kind':'chapter|scene|character|item|puzzle|recipe|placement|dialogue|dialogue_node|dialogue_choice|asset','entity':{...}}
oder {'op':'delete','kind':'chapter|scene|character|item|puzzle|recipe|placement|dialogue|dialogue_node|dialogue_choice|asset','id':'...'}.
Benutze ausschließlich die vorhandenen Datenfelder aus der aktuellen Story.
Für neue Gegenstände: id, name, description, scene_id, role ('decoration' oder 'pickup'), optional given_by (lokaler NPC mit Dialog, nur pickup), keep_unreferenced=true fuer bewusst erhaltene Inventargegenstaende ohne Raetselreferenz (pickup oder crafted, letztere mit Rezept).
Für Positionen: {'item_id':'ID','x':ganze_Zahl,'y':ganze_Zahl}.
Für Dialoge: Lege erst Sprecher als character an, dann dialogue, dialogue_node
und bei Verzweigungen dialogue_choice. Optional requires_inventory als Liste von Inventar-IDs: alle müssen im Besitz sein. Null beendet eine Gesprächsroute.
Jeder Dialogknoten muss vom Start erreichbar sein und einen möglichen Abschluss haben.
AssetRef speichert nur referenzierte Herkunft und SHA-256-Hash; er erfindet keine Binärdatei.
Bestehende Entities bei Änderungen vollständig mit allen Feldern zurückgeben.
Verwende stabile ASCII-IDs und gültige Referenzen. Maximal 100 Operationen.
Schreibe niemals Python, SCUMM-Skripte, Markdown oder Kommentare.
Lösche keine erzählerisch wichtigen Elemente, es sei denn, der Autor verlangt es.
Wenn die Story nicht eindeutig geändert werden kann, liefere eine leere Liste.
Die Änderungen werden vor einer Übernahme technisch geprüft und angezeigt."""

_ENTITY_SCHEMAS = {"chapter": Chapter, "scene": Scene, "character": Character,
                   "item": Item, "puzzle": Puzzle, "recipe": Recipe, "placement": Placement,
                   "dialogue": Dialogue, "dialogue_node": DialogueNode,
                   "dialogue_choice": DialogueChoice, "asset": AssetRef}


def proposal_messages(raw_story: str, request: str, *,
                      image: LocalObjectImage | None = None) -> tuple[str, str]:
    """Bound and canonicalize inputs passed to any text-generation provider."""
    if not isinstance(request, str) or not request.strip() or len(request) > 8_000:
        raise ValueError("Bitte einen Änderungswunsch mit maximal 8000 Zeichen eingeben")
    canonical = canonical_story_json(parse_story_document(raw_story))
    if len(canonical) > 150_000:
        raise ValueError("Story ist für diese KI-Vorschau zu groß")
    payload = {"story": json.loads(canonical), "request": request.strip()}
    if image is not None:
        payload["local_object_image"] = image.metadata()
    user = json.dumps(payload, ensure_ascii=False)
    field_guide = "\nZulässige Entity-Felder (vollständig für put):\n" + "\n".join(
        f"- {kind}: {', '.join(field.name for field in fields(cls))}"
        for kind, cls in _ENTITY_SCHEMAS.items())
    image_guide = ("\nEine lokale Bilddatei bleibt im Studio. Verwende local_object_image nur als "
                   "Quelle einer Objektbild-Referenz und kopiere source_id und digest unverändert. "
                   "Weise sie nur einmal einem passenden Gegenstand zu." if image is not None else "")
    return SYSTEM_INSTRUCTIONS + field_guide + image_guide, user


def preview_ai_response(raw_story: str, response_json: str) -> StudioProposal:
    """Apply an untrusted response only in memory, with full deterministic gates."""
    return _preview_ai_operations(raw_story, parse_operations(response_json))


def _preview_ai_operations(raw_story, operations):
    if not operations:
        raise ValueError("Der Vorschlag enthält keine Änderungen")
    changed, report = edit_story(parse_story_document(raw_story), operations)
    warning = export_warning(changed)
    canonical = canonical_story_json(changed)
    parse_story_document(canonical)
    preview = prepare_proposal(raw_story, StudioEdit(canonical, replace(report, export_warning=warning)))
    return replace(preview, operations=operations)


def revise_ai_proposal(raw_story: str, original: StudioProposal, selected) -> StudioProposal:
    """Preview a subset of the original trusted operation list against the same base.

    Do not apply a patch to the candidate story: consolidation and playability
    must run again together for exactly what the author kept.
    """
    if canonical_story_json(parse_story_document(raw_story)) != original.base_json:
        raise ValueError("Die Story hat sich seit der Vorschau geändert. Bitte neu prüfen.")
    if (not isinstance(selected, (list, tuple)) or not selected
            or any(type(index) is not int or not 0 <= index < len(original.operations) for index in selected)
            or len(set(selected)) != len(selected)):
        raise ValueError("Bitte vorhandene Änderungen aus der Vorschau auswählen.")
    indices = set(selected)
    return _preview_ai_operations(raw_story, tuple(
        operation for index, operation in enumerate(original.operations) if index in indices))


def propose_story_change(raw_story: str, request: str,
                         generate: Callable[[str, str], str], *,
                         image: LocalObjectImage | None = None) -> StudioProposal:
    """Provider-injected LLM request, returning a preview rather than a mutation."""
    system, user = proposal_messages(raw_story, request, image=image)
    response = generate(system, user)
    if not isinstance(response, str):
        raise ValueError("KI-Antwort ist kein JSON-Text")
    if image is None:
        return preview_ai_response(raw_story, response)
    allowed = json.loads(user)["local_object_image"]
    operations = parse_operations(response)
    assets = [operation.entity for operation in operations
              if isinstance(operation, PutEntity) and operation.kind == "asset"]
    if len(assets) > 1 or any(
            any(getattr(asset, key) != allowed[key] for key in ("source_id", "digest", "target_kind", "asset_kind"))
            for asset in assets):
        raise ValueError("Die KI-Referenz passt nicht zur lokal ausgewählten Bilddatei.")
    return _preview_ai_operations(raw_story, operations)
