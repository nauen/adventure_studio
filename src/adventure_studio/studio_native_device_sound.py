"""Lossless authoring boundary for an independent, device-selected sound ID."""

from base64 import b64decode, b64encode
from binascii import Error as BinaryEncodingError
from dataclasses import dataclass
from hashlib import sha256
import re

from .scumm_native_soun import NativeSoundVariant, pack_native_soun, unpack_native_soun


_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]*")


@dataclass(frozen=True)
class NativeDeviceSoundAsset:
    id: str
    room: str
    soun: bytes


@dataclass(frozen=True)
class DeviceSoundPreviewRow:
    kind: str
    payload_bytes: int
    payload_sha256: str


def _validate_identity(asset: NativeDeviceSoundAsset) -> None:
    if not isinstance(asset.id, str) or not _ID.fullmatch(asset.id):
        raise ValueError("Die native Sound-ID ist kein gültiger ScummC-Name.")
    if not isinstance(asset.room, str) or not _ID.fullmatch(asset.room):
        raise ValueError("Der Zielraum ist kein gültiger ScummC-Name.")


def create_device_sound(room: str, sound_id: str,
                        variants: tuple[NativeSoundVariant, ...]) -> NativeDeviceSoundAsset:
    asset = NativeDeviceSoundAsset(sound_id, room, pack_native_soun(variants))
    _validate_identity(asset)
    return asset


def encode_device_sound(asset: NativeDeviceSoundAsset) -> dict:
    _validate_identity(asset)
    unpack_native_soun(asset.soun)
    return {"id": asset.id, "room": asset.room, "soun_b64": b64encode(asset.soun).decode("ascii"),
            "sha256": sha256(asset.soun).hexdigest()}


def decode_device_sound(data: dict) -> NativeDeviceSoundAsset:
    if (not isinstance(data, dict) or set(data) != {"id", "room", "soun_b64", "sha256"}
            or not isinstance(data["soun_b64"], str)):
        raise ValueError("Ungültige SOUN-Zuordnung für das Studio-Projekt.")
    try:
        native = b64decode(data["soun_b64"], validate=True)
    except (ValueError, BinaryEncodingError) as error:
        raise ValueError("Die gespeicherten SOUN-Bytes sind ungültig.") from error
    if data["sha256"] != sha256(native).hexdigest():
        raise ValueError("SHA-256 der gespeicherten SOUN-Ressource stimmt nicht.")
    asset = NativeDeviceSoundAsset(data["id"], data["room"], native)
    _validate_identity(asset)
    unpack_native_soun(native)
    return asset


def preview_device_sound(asset: NativeDeviceSoundAsset) -> tuple[DeviceSoundPreviewRow, ...]:
    _validate_identity(asset)
    return tuple(DeviceSoundPreviewRow(variant.kind, len(variant.data), sha256(variant.data).hexdigest())
                 for variant in unpack_native_soun(asset.soun))


def validate_device_sound_targets(assets: tuple[NativeDeviceSoundAsset, ...], *,
                                  rooms: set[str], reserved_ids: set[str]) -> None:
    used = {name.casefold() for name in reserved_ids | rooms}
    for asset in assets:
        _validate_identity(asset)
        if asset.room not in rooms:
            raise ValueError(f"Zielraum {asset.room} ist nicht im aktuellen Projekt.")
        folded = asset.id.casefold()
        if folded in used:
            raise ValueError(f"Sound-ID {asset.id} ist im Projekt schon belegt.")
        unpack_native_soun(asset.soun)
        used.add(folded)


def native_device_sound_files(assets: tuple[NativeDeviceSoundAsset, ...]) -> dict[str, bytes]:
    """Plan a lossless export without touching ordinary MIDI or VOC resources."""
    validate_device_sound_targets(assets, rooms={asset.room for asset in assets}, reserved_ids=set())
    return {f"{asset.id}.soun": asset.soun for asset in sorted(assets, key=lambda a: a.id)}
