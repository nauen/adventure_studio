"""Untrusted natural-language proposal boundary; never generates game code."""

from __future__ import annotations

import json
from dataclasses import fields, replace
from collections.abc import Callable

from .story import (AssetRef, Chapter, Character, Dialogue, DialogueChoice,
                    DialogueNode, Item, Placement, Puzzle, Recipe, Scene)
from .story_changes import edit_story, create_story
from .story_document import canonical_story_json, parse_story_document
from .story_protocol import parse_operations
from .studio_service import StudioEdit, StudioProposal, export_warning, prepare_proposal


SYSTEM_INSTRUCTIONS = """Du bist die Story-Regie für ein SCUMM-v6-Adventure.
Antworte ausschließlich als JSON-Objekt mit dem Schlüssel 'operations' (Liste).
Jede Operation ist entweder:
{'op':'put','kind':'chapter|scene|character|item|puzzle|recipe|placement|dialogue|dialogue_node|dialogue_choice|asset','entity':{...}}
oder {'op':'delete','kind':'chapter|scene|character|item|puzzle|recipe|placement|dialogue|dialogue_node|dialogue_choice|asset','id':'...'}
oder {'op':'set','kind':'story','field':'starting_scene_id|final_puzzle_id','value':'ID'}.
Startszene und endgültiges Rätsel dürfen gemeinsam mit neuen oder geänderten Szenen, Gegenständen, Rätseln und Dialogen im selben Vorschlag gesetzt werden. Jede Ziel-ID muss im vollständigen Ergebnis vorhanden sein; die Story muss lösbar bleiben. Jede Story-Eigenschaft höchstens einmal setzen.
Benutze ausschließlich die vorhandenen Datenfelder aus der aktuellen Story.
Für neue Gegenstände: id, name, description, scene_id, role ('decoration' oder 'pickup'), optional given_by (lokaler NPC mit Dialog, nur pickup), optional given_on_choice (Antwort-ID dieses NPC, Übergabe nach der Antwort), optional given_by_puzzle (Inventarrätsel desselben Raums, Übergabe nach Lösung, nicht zusammen mit NPC-Quelle), keep_unreferenced=true fuer bewusst erhaltene Inventargegenstaende ohne Raetselreferenz (pickup oder crafted, letztere mit Rezept).
Für örtliche Rätsel (puzzle ohne opens_scene_id) optional target_label und target_description als sichtbarer Name und Beschreibung; title ist die Erfolgsmeldung. Vorhandene legacy_route_index niemals verändern.
Für Positionen: {'item_id':'ID','x':ganze_Zahl,'y':ganze_Zahl}.
Für Dialoge: Lege erst Sprecher als character an, dann dialogue, dialogue_node
und bei Verzweigungen dialogue_choice. Optional requires_inventory als Liste von Inventar-IDs: alle müssen im Besitz sein. Null beendet eine Gesprächsroute.
Jeder Dialogknoten muss vom Start erreichbar sein und einen möglichen Abschluss haben.
AssetRef speichert nur eine tatsächlich freigegebene Herkunft und den SHA-256-Hash; er erfindet keine Binärdatei. Erfinde keine neuen Bildreferenzen: Der Autor erstellt und bestätigt die tatsächliche Raumressource im Bildauftrag.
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


def _request_field_guide(request):
    if not isinstance(request, str) or not request.strip() or len(request) > 8_000:
        raise ValueError("Bitte einen Änderungswunsch mit maximal 8000 Zeichen eingeben")
    return "\nZulässige Entity-Felder (vollständig für put):\n" + "\n".join(
        f"- {kind}: {', '.join(field.name for field in fields(cls))}"
        for kind, cls in _ENTITY_SCHEMAS.items())


def proposal_messages(raw_story: str, request: str) -> tuple[str, str]:
    """Bound and canonicalize inputs passed to any text-generation provider."""
    guide = _request_field_guide(request)
    canonical = canonical_story_json(parse_story_document(raw_story))
    if len(canonical) > 150_000:
        raise ValueError("Story ist für diese KI-Vorschau zu groß")
    user = json.dumps({"story": json.loads(canonical), "request": request.strip()}, ensure_ascii=False)
    return SYSTEM_INSTRUCTIONS + guide, user


def new_proposal_messages(request: str) -> tuple[str, str]:
    """For a new project send only the idea, not the previously open story."""
    guide=_request_field_guide(request)
    system=(SYSTEM_INSTRUCTIONS + "\nNEUES PROJEKT: Die Story ist leer. Lege ein vollständiges eigenes Abenteuer an, "
            "einschließlich Kapitel, Räume, benötigter Gegenstände und Rätsel, Startszene und Spielziel. "
            "Benutze nur put und set; keine Löschungen, keine manuelle Startvorlage und keine erfundenen AssetRefs. "
            "Der vollständige Entwurf muss lösbar und ohne zusätzliche Runtime im SCUMM-v6-Adapter exportierbar sein.")
    return system+guide, json.dumps({"story":None,"request":request.strip()},ensure_ascii=False)


def preview_new_ai_response(response_json: str) -> StudioProposal:
    operations=parse_operations(response_json)
    if not operations:
        raise ValueError("Der Vorschlag enthält kein neues Abenteuer.")
    story,report=create_story(operations)
    warning=export_warning(story)
    if warning:
        raise ValueError(warning)
    canonical=canonical_story_json(story)
    parse_story_document(canonical)
    return StudioProposal("",StudioEdit(canonical,report))

def preview_ai_response(raw_story: str, response_json: str) -> StudioProposal:
    """Apply an untrusted response only in memory, with full deterministic gates."""
    operations = parse_operations(response_json)
    if not operations:
        raise ValueError("Der Vorschlag enthält keine Änderungen")
    changed, report = edit_story(parse_story_document(raw_story), operations)
    warning = export_warning(changed)
    canonical = canonical_story_json(changed)
    parse_story_document(canonical)
    return prepare_proposal(raw_story, StudioEdit(canonical, replace(report, export_warning=warning)))


def propose_story_change(raw_story: str, request: str,
                         generate: Callable[[str, str], str]) -> StudioProposal:
    """Provider-injected LLM request, returning a preview rather than a mutation."""
    system, user = proposal_messages(raw_story, request)
    response = generate(system, user)
    if not isinstance(response, str):
        raise ValueError("KI-Antwort ist kein JSON-Text")
    return preview_ai_response(raw_story, response)
