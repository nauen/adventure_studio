"""Author review of untrusted, declarative story proposals."""

from dataclasses import asdict, dataclass
import json

from .story_ai import (preview_ai_response, proposal_messages, preview_new_ai_response, new_proposal_messages)
from .story_document import canonical_story_json, parse_story_document
from .story_protocol import parse_operations
from .studio_service import StudioProposal, report_text


@dataclass(frozen=True)
class AIReview:
    base_json: str
    operations_json: str

    def entries(self):
        return json.loads(self.operations_json)["operations"]


@dataclass(frozen=True)
class CheckedSelection:
    review: AIReview
    indices: tuple[int, ...]
    proposal: StudioProposal


def _canonical(raw):
    return canonical_story_json(parse_story_document(raw))


def start_review(raw, response):
    if not isinstance(response, str):
        raise ValueError("KI-Antwort ist kein JSON-Text.")
    proposal = preview_ai_response(raw, response)
    return AIReview(proposal.base_json, response), describe_changes(proposal)


def generate_review(raw, request, provider):
    return start_review(raw, provider(*proposal_messages(raw, request)))


def start_new_review(response):
    if not isinstance(response,str):
        raise ValueError("KI-Antwort ist kein JSON-Text.")
    proposal=preview_new_ai_response(response)
    return AIReview("",response),describe_changes(proposal)


def generate_new_review(request,provider):
    return start_new_review(provider(*new_proposal_messages(request)))


ENDPOINT_LABELS = {"starting_scene_id": "Startszene", "final_puzzle_id": "Spielziel"}


def _identity(entry):
    if entry["kind"] == "story":
        return "story", entry["field"]
    entity = entry.get("entity", {})
    return entry["kind"], entry.get("id", entity.get("id", entity.get("item_id")))


def choices(review):
    result = []
    for index, entry in enumerate(review.entries()):
        if entry["kind"] == "story":
            label = f"{ENDPOINT_LABELS[entry['field']]} ändern"
        else:
            label = (f"{'Entfernen' if entry['op'] == 'delete' else 'Anlegen/Ändern'}: "
                     f"{_identity(entry)[0]} · {_identity(entry)[1]}")
        result.append((label, str(index)))
    return result


def editable_fields(review, index):
    entry = review.entries()[int(index)]
    if entry["kind"] == "story":
        return ["value"]
    return sorted(set(entry.get("entity", {})) - {"item_id" if entry["kind"] == "placement" else "id", "legacy_route_index"})


def field_value(review, index, field):
    if field not in editable_fields(review, index):
        raise ValueError("Wähle ein bearbeitbares Feld.")
    entry = review.entries()[int(index)]
    value = entry["value"] if entry["kind"] == "story" else entry["entity"][field]
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def change_field(review, index, field, value):
    if field not in editable_fields(review, index):
        raise ValueError("Wähle ein bearbeitbares Feld.")
    entries = review.entries()
    entry = entries[int(index)]
    entity = entry if entry["kind"] == "story" else entry["entity"]
    if isinstance(entity[field], str):
        entity[field] = value
    else:
        try:
            entity[field] = json.loads(value)
        except (ValueError, TypeError) as error:
            raise ValueError("Ungültiger Wert für dieses Feld.") from error
    response = json.dumps({"operations": entries}, ensure_ascii=False)
    parse_operations(response)
    return AIReview(review.base_json, response)


def _indices(selected, length):
    allowed = {str(index): index for index in range(length)}
    if not selected or len(set(selected)) != len(selected) or any(x not in allowed for x in selected):
        raise ValueError("Wähle mindestens eine vorgeschlagene Änderung.")
    return tuple(sorted(allowed[x] for x in selected))


def check_selection(raw, review, selected):
    if review is None or _canonical(raw) != review.base_json:
        raise ValueError("Die Story hat sich geändert. Erstelle einen neuen Vorschlag.")
    return _check_selected(review,selected,lambda response:preview_ai_response(raw,response))


def check_new_selection(review,selected):
    if review is None or review.base_json!="":
        raise ValueError("Bitte zuerst einen neuen KI-Entwurf prüfen.")
    return _check_selected(review,selected,preview_new_ai_response)


def _check_selected(review,selected,preview):
    entries = review.entries()
    indices = _indices(selected, len(entries))
    operations = [entries[index] for index in indices]
    proposal = preview(json.dumps({"operations": operations}, ensure_ascii=False))
    allowed = {_identity(entry) for entry in operations}
    report = proposal.edit.report
    changed = {(change.kind, change.id) for change in report.changes}
    if report.starting_scene_change:
        changed.add(("story", "starting_scene_id"))
    if report.final_goal_change:
        changed.add(("story", "final_puzzle_id"))
    if not changed <= allowed:
        raise ValueError("Die Auswahl verändert weitere Einträge. Prüfe die zusammengehörigen Änderungen.")
    if not changed:
        raise ValueError("Die Auswahl ändert nichts an der Story.")
    return CheckedSelection(review, indices, proposal)


def checked_proposal(raw, review, selected, checked):
    if (checked is None or review != checked.review or review is None
            or _indices(selected, len(review.entries())) != checked.indices
            or _canonical(raw) != review.base_json):
        raise ValueError("Prüfe die aktuelle Auswahl vor dem Übernehmen erneut.")
    return checked.proposal


def checked_new_proposal(review,selected,checked):
    if (review is None or review.base_json!="" or checked is None or checked.review!=review
            or _indices(selected,len(review.entries()))!=checked.indices
            or checked.proposal.base_json!=""):
        raise ValueError("Prüfe die aktuelle Auswahl vor dem Erstellen des neuen Projekts erneut.")
    return checked.proposal


def validate_linked_review(proposal, native_raw, linked):
    """The selected Story must still compose with an already authored native layer."""
    if linked and native_raw and (proposal.edit.report.starting_scene_change or
                                  proposal.edit.report.final_goal_change or
                                  any(c.kind == 'asset' for c in proposal.edit.report.changes)):
        from .studio_sequences import compose_story_project
        compose_story_project(proposal.edit.story_json, native_raw)
    return proposal


def describe_changes(proposal):
    details = []
    for change in proposal.edit.report.changes:
        before = asdict(change.before) if change.before is not None else {}
        after = asdict(change.after) if change.after is not None else {}
        details.append(f"{change.kind} · {change.id}")
        for field in sorted(before.keys() | after.keys()):
            old, new = before.get(field), after.get(field)
            if old != new:
                left = json.dumps(old, ensure_ascii=False) if field in before else "—"
                right = json.dumps(new, ensure_ascii=False) if field in after else "—"
                details.append(f"  {field}: {left} → {right}")
    return "\n".join([*details, "", report_text(proposal.edit.report)])
