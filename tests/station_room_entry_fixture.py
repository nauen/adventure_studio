"""Observably distinct audio and artwork for the Station room-entry cue."""
from pathlib import Path

from adventure_studio.scumm_voc_fixture import original_voc_effect

ARRIVAL_ID = "EntrySignal"
ARRIVAL_FREQUENCY = 1130
ARRIVAL_COLOR = (80, 195, 160)
COMPLETED_COLOR = (212, 108, 38)
IDLE_COLOR = (39, 49, 62)
CEILING_INDEX = 9
CEILING_SAMPLE = (104, 4)
STOCK_SAMPLE = (400, 192)


def prepare_sound(folder):
    """Provide the file a browser author will import, not a pre-edited project."""
    sound = Path(folder) / f"{ARRIVAL_ID}.voc"
    sound.write_bytes(original_voc_effect(ARRIVAL_FREQUENCY, 5000))
    return sound


def verify_service_fixture(document):
    room = next(room for room in document.rooms if room.name == "Service")
    x, y = CEILING_SAMPLE
    index = room.pixels[y * room.geometry.room_width + x]
    if index != CEILING_INDEX or room.palette[index] != IDLE_COLOR:
        raise ValueError("Arrival probe no longer samples the original Service ceiling")
    if any(asset.id == ARRIVAL_ID for asset in (*document.sound_assets, *document.device_sound_assets)):
        raise ValueError("The new arrival sound already exists in the source project")
