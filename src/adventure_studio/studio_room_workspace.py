"""Preview routing for the visual room workspace, without changing project data."""

from .scumm_project import parse_document
from .studio_sequences import exit_arrival_info, render_exit_arrival_preview
from .studio_sequences import render_native_hotspot_preview, render_room_walkbox_preview


def room_workspace_preview(raw, room, mode, *, hotspot=None, position=None,
                           walkbox=None, walkbox_draft=None):
    """Return the preview image and its room; the selected editing room is unchanged.

    An arrival uses the destination's geometry even though the selected exit
    belongs to the source room. Other tools always show the editing room.
    """
    if not raw or not room:
        return None, None
    if mode == "arrival":
        info = exit_arrival_info(raw, room, hotspot)
        return ((render_exit_arrival_preview(raw, room, hotspot, position), info[0])
                if info else (None, None))
    selected = next((item for item in parse_document(raw).rooms if item.name == room), None)
    if selected is None:
        return None, None
    if mode == "hotspots":
        return render_native_hotspot_preview(raw, room, hotspot, position), room
    if mode == "walkboxes":
        return render_room_walkbox_preview(raw, room, walkbox, walkbox_draft), room
    if mode != "background":
        raise ValueError(f"Unbekanntes Raumwerkzeug: {mode}")
    from PIL import Image

    size = selected.geometry.room_width, selected.geometry.room_height
    image = Image.frombytes("P", size, selected.pixels)
    image.putpalette([channel for rgb in selected.palette for channel in rgb])
    return image.convert("RGB"), room
