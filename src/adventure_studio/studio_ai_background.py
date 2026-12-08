"""Resolve a single local background only against an author's approved upload."""
from collections.abc import Callable
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .scumm_assets import RoomAsset
from .scumm_project import canonical_json, parse_document
from .story_ai import preview_ai_response, proposal_messages
from .story_document import canonical_story_json, parse_story_document
from .studio_preview import native_background_image
from .studio_sequences import compose_story_project, import_room_background
from .studio_service import StudioProposal, accept_proposal, export_warning


@dataclass(frozen=True)
class StagedBackground:
    source_id: str
    digest: str
    before: RoomAsset
    after: RoomAsset


def stage_background(native: str, room: str, source_id: str, png: bytes) -> StagedBackground:
    """Import a trusted local snapshot; no path or data is taken from the proposal."""
    before = next((item for item in parse_document(native).rooms if item.name == room), None)
    if before is None:
        raise ValueError("Bitte einen vorhandenen Raum für das Bild wählen")
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Bitte eine gültige PNG-Datei auswählen")
    digest = sha256(png).hexdigest()
    with TemporaryDirectory() as work:
        snapshot = Path(work) / "background.png"
        snapshot.write_bytes(png)
        draft = parse_document(import_room_background(native, room, str(snapshot)))
    after = next(item for item in draft.rooms if item.name == room)
    return StagedBackground(source_id, digest, before, after)


def propose_background_change(story: str, native: str, request: str,
                              staged: StagedBackground,
                              generate: Callable[[str, str], str]) -> StudioProposal:
    """Share only the approved candidate's identifier, room and digest."""
    current_room = next((room for room in parse_document(native).rooms if room.name == staged.before.name), None)
    if current_room != staged.before:
        raise ValueError("Der Zielraum wurde seit der Bildvorschau geändert")
    system, user = proposal_messages(story, request)
    payload = json.loads(user)
    payload["available_background"] = {
        "target_id": staged.before.name, "source_id": staged.source_id, "digest": staged.digest,
    }
    system += (
        "\nFür diese Änderung ist genau ein vom Autor bereitgestelltes Bild unter available_background verfügbar. "
        "Verwende einen neuen AssetRef mit target_kind=scene und asset_kind=background sowie genau diesen "
        "Werten für target_id, source_id und digest. Erfinde kein Bild und gib keinen Dateipfad an."
    )
    response = generate(system, json.dumps(payload, ensure_ascii=False))
    if not isinstance(response, str):
        raise ValueError("KI-Antwort ist kein JSON-Text")
    pending = preview_ai_response(story, response)
    # Validate the combined draft without storing it. The same check must
    # run against the current Studio state again on explicit approval.
    approve_background(story, native, pending, staged, staged)
    return replace(pending, validate_native_on_apply=True, background=staged)


def _matching_native(native: str, previewed: StagedBackground, current_upload: StagedBackground):
    if previewed != current_upload:
        raise ValueError("Das Bild stimmt nicht mit der freigegebenen Vorschau überein")
    document = parse_document(native)
    original = next((room for room in document.rooms if room.name == previewed.before.name), None)
    if original != previewed.before:
        raise ValueError("Der Zielraum wurde seit der Bildvorschau geändert")
    return document


def background_review_images(native: str, previewed: StagedBackground, current_upload: StagedBackground):
    """Render the still-current reviewed before/after pair without storing it."""
    _matching_native(native, previewed, current_upload)
    return native_background_image(previewed.before), native_background_image(previewed.after)


def approve_background(story: str, native: str, proposal: StudioProposal,
                       previewed: StagedBackground, current_upload: StagedBackground) -> tuple[str, str]:
    """Validate both layers, then return one complete project state to the caller."""
    candidate = parse_story_document(accept_proposal(story, proposal))
    if parse_story_document(story).assets or len(candidate.assets) != 1:
        raise ValueError("Für dieses Bild ist genau ein neuer lokaler Verweis nötig")
    asset, = candidate.assets
    expected = ("scene", previewed.before.name, "background", previewed.source_id, previewed.digest)
    actual = (asset.target_kind, asset.target_id, asset.asset_kind, asset.source_id, asset.digest)
    if actual != expected:
        raise ValueError("Das Bild stimmt nicht mit der freigegebenen Vorschau überein")
    document = _matching_native(native, previewed, current_upload)
    updated = canonical_json(replace(document, rooms=tuple(
        previewed.after if item.name == asset.target_id else item for item in document.rooms
    )))
    # The proposal's reference is only a pending request, not part of the save.
    # The normal export consumes the already-validated embedded room pixels.
    resolved = canonical_story_json(replace(candidate, assets=()))
    compose_story_project(resolved, updated)
    return resolved, updated


def read_background_upload(native: str, room: str, path: str) -> StagedBackground:
    """Read the author's upload, never a path named by a provider."""
    try:
        return stage_background(native, room, "StudioBackgroundUpload", Path(path).read_bytes())
    except OSError as exc:
        raise ValueError("Das PNG konnte nicht geöffnet werden") from exc


def resolved_review(story: str, native: str, proposal: StudioProposal, room: str,
                    path: str | None) -> tuple[StudioProposal, str]:
    """Resolve the approved layer again before displaying or accepting changes."""
    if proposal.background is None or not path:
        raise ValueError("Bitte die freigegebene PNG-Datei erneut auswählen")
    current = read_background_upload(native, room, path)
    resolved, updated = approve_background(story, native, proposal, proposal.background, current)
    report = replace(proposal.edit.report, export_warning=export_warning(parse_story_document(resolved)))
    return replace(proposal, edit=replace(proposal.edit, story_json=resolved, report=report)), updated
