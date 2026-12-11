"""Bind a Studio preview to the exact device files, destination, and project."""

from collections.abc import Mapping
from dataclasses import dataclass
from hashlib import sha256

from .scumm_native_soun import NativeSoundVariant, unpack_linked_sound
from .studio_native_device_sound import (
    DeviceSoundPreviewRow, NativeDeviceSoundAsset, create_device_sound,
    preview_device_sound, validate_device_sound_targets,
)


@dataclass(frozen=True)
class NativeDeviceSoundPreview:
    asset: NativeDeviceSoundAsset
    rows: tuple[DeviceSoundPreviewRow, ...]
    project_sha256: str
    block_sha256: str | None = None


def _fingerprint(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Bitte zuerst ein natives Studio-Projekt öffnen.")
    return sha256(raw.encode("utf-8")).hexdigest()


def preview_device_sound_upload(raw: str, room: str, identifier: str,
                                uploads: Mapping[str, bytes | None], *,
                                rooms: set[str], reserved_ids: set[str],
                                sound_block: bytes | None = None) -> NativeDeviceSoundPreview:
    fingerprint = _fingerprint(raw)
    variants = tuple(NativeSoundVariant(kind, payload) for kind, payload in uploads.items()
                     if payload is not None)
    block_digest = None
    if sound_block is not None:
        if variants:
            raise ValueError("Bitte entweder den vollständigen SOUN-Block oder einzelne Tonvarianten auswählen.")
        variants = unpack_linked_sound(sound_block)
        block_digest = sha256(sound_block).hexdigest()
    asset = create_device_sound(room, identifier, variants)
    validate_device_sound_targets((asset,), rooms=rooms, reserved_ids=reserved_ids)
    return NativeDeviceSoundPreview(asset, preview_device_sound(asset), fingerprint, block_digest)


def accept_device_sound_upload(raw: str, room: str, identifier: str,
                               uploads: Mapping[str, bytes | None], preview: NativeDeviceSoundPreview | None,
                               *, rooms: set[str], reserved_ids: set[str],
                               sound_block: bytes | None = None) -> NativeDeviceSoundAsset:
    stale = "Datei, Sound-ID, Raum oder Projekt wurden geändert. Bitte nochmals prüfen."
    if (preview is None or preview.project_sha256 != _fingerprint(raw)
            or (room, identifier) != (preview.asset.room, preview.asset.id)):
        raise ValueError(stale)
    current = preview_device_sound_upload(raw, room, identifier, uploads,
                                          rooms=rooms, reserved_ids=reserved_ids, sound_block=sound_block)
    if current != preview:
        raise ValueError(stale)
    return current.asset
