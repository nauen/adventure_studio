"""Materialize a reviewed object-image reference into an isolated native draft."""
from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from .studio_ai_review import AISelectionReview

from .story import AssetRef
from .story_changes import PutEntity
from .story_document import canonical_story_json, parse_story_document
from .studio_sequences import compose_story_project, import_object_base_image


@dataclass(frozen=True)
class ReviewObjectImage:
    resource: AssetRef
    target_label: str
    story: str
    native: str


def prepare_review_object_image(candidate_raw: str, original_native: str | None,
                                asset_id: str, png: bytes) -> ReviewObjectImage:
    """Bind the selected real file only; never fetch URLs or mutate the live project."""
    story = parse_story_document(candidate_raw)
    asset = next((entry for entry in story.assets if entry.id == asset_id), None)
    if asset is None or (asset.target_kind, asset.asset_kind) != ("item", "object_sprite"):
        raise ValueError("Bitte ein vorgeschlagenes Objektbild wählen.")
    if not isinstance(png, bytes) or sha256(png).hexdigest() != asset.digest:
        raise ValueError("Das ausgewählte Bild entspricht nicht der geprüften Referenz.")
    item = next(candidate for candidate in story.items if candidate.id == asset.target_id)
    # The export adapter still rejects unresolved AssetRefs. Remove only the
    # one this draft binds to real embedded native pixels, and keep the typed
    # reference alongside the isolated draft for its review summary.
    without_resolved_reference = replace(story, assets=tuple(a for a in story.assets if a.id != asset.id))
    proposed = canonical_story_json(without_resolved_reference)
    native = compose_story_project(proposed, original_native)
    with TemporaryDirectory(prefix="studio-reviewed-object-") as work:
        path = Path(work) / "review.png"
        path.write_bytes(png)
        native = import_object_base_image(native, item.scene_id, item.id, str(path))
    return ReviewObjectImage(asset, item.name, proposed, native)


def _native_snapshot(raw):
    from .scumm_project import canonical_json, parse_document

    return canonical_json(parse_document(raw)) if raw is not None else None


@dataclass(frozen=True)
class PendingAIObjectImage:
    review: AISelectionReview
    base_native: str | None
    prepared: ReviewObjectImage

    def review_description(self):
        return f"Objektbild: {self.prepared.target_label} · ausgewählte lokale PNG-Datei"

    def accept(self, raw, native_raw, review, selection, png):
        """Return Story and native drafts together, or change neither."""
        if review != self.review or _native_snapshot(native_raw) != self.base_native:
            raise ValueError("Projekt oder geprüfter Vorschlag wurde geändert. Bitte das Objektbild erneut prüfen.")
        review.accept(raw, selection)
        if not isinstance(png, bytes) or sha256(png).hexdigest() != self.prepared.resource.digest:
            raise ValueError("Die lokale Datei wurde geändert oder entfernt. Bitte das Objektbild erneut prüfen.")
        return self.prepared.story, self.prepared.native


def stage_ai_object_image(raw, native_raw, review, selection, asset_id, png):
    """Prepare a separate candidate for a subsequent explicit confirmation."""
    verified_candidate = review.accept(raw, selection)
    snapshot = _native_snapshot(native_raw)
    image = prepare_review_object_image(verified_candidate, snapshot, asset_id, png)
    return PendingAIObjectImage(review, snapshot, image)


def stage_selected_ai_object_image(raw, native_raw, review, selection, png):
    """Stage only the image operation explicitly included in the reviewed subset."""
    images = [operation.entity for operation in review.reviewed.operations
              if isinstance(operation, PutEntity) and operation.kind == "asset"]
    if not images:
        review.accept(raw, selection)
        return None
    if len(images) != 1 or not isinstance(png, bytes):
        raise ValueError("Für das ausgewählte Objektbild genau eine passende lokale PNG-Datei wählen.")
    return stage_ai_object_image(raw, native_raw, review, selection, images[0].id, png)
