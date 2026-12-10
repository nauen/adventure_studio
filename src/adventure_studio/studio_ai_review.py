"""Small view model for explicit author review of a proposed AI selection."""
from dataclasses import dataclass

from .story_ai import revise_ai_proposal
from .story_changes import PutEntity
from .studio_service import StudioProposal, accept_proposal


_LABELS = {
    "chapter": "Kapitel", "scene": "Szene", "character": "Figur",
    "item": "Gegenstand", "puzzle": "Rätsel", "recipe": "Rezept",
    "placement": "Position", "dialogue": "Dialog", "dialogue_node": "Dialogzeile",
    "dialogue_choice": "Antwort", "asset": "Ressource",
}


@dataclass(frozen=True)
class AISelectionReview:
    original: StudioProposal
    reviewed: StudioProposal
    selected: tuple[int, ...]

    @classmethod
    def from_proposal(cls, proposal):
        if not proposal.operations:
            raise ValueError("Keine auswählbaren KI-Änderungen in der Vorschau.")
        return cls(proposal, proposal, tuple(range(len(proposal.operations))))

    def choices(self):
        names = {(change.kind, change.id): change for change in self.original.edit.report.changes}
        placed_names = {operation.entity.id: operation.entity.name
                        for operation in self.original.operations
                        if isinstance(operation, PutEntity) and operation.kind == "item"}
        result = []
        for index, operation in enumerate(self.original.operations):
            put = isinstance(operation, PutEntity)
            identifier = operation.entity.id if put else operation.id
            diff = names.get((operation.kind, identifier))
            entity = operation.entity if put else (diff.before if diff else None)
            label = getattr(entity, "name", None) or getattr(entity, "title", None) or identifier
            if operation.kind == "placement" and entity is not None:
                label = placed_names.get(entity.item_id, label)
            action = ("Prüfen" if diff is None else "Hinzufügen" if diff.before is None else "Bearbeiten") if put else "Entfernen"
            group = _LABELS[operation.kind]
            if operation.kind == "asset" and entity is not None and (
                    entity.target_kind, entity.asset_kind) == ("item", "object_sprite"):
                group = "Objektbild"
                label = placed_names.get(entity.target_id, entity.target_id)
            result.append((f"{group}: {label} · {action}", index))
        return result

    def recheck(self, raw, selected):
        candidate = revise_ai_proposal(raw, self.original, selected)
        return AISelectionReview(self.original, candidate, tuple(sorted(selected)))

    def accept(self, raw, selection_on_screen):
        # A checkbox change alone is not consent to use the previous candidate.
        if (not isinstance(selection_on_screen, (list, tuple))
                or any(type(index) is not int for index in selection_on_screen)
                or tuple(sorted(selection_on_screen)) != self.selected):
            raise ValueError("Die Auswahl wurde geändert. Bitte vor der Übernahme erneut prüfen.")
        return accept_proposal(raw, self.reviewed)
