"""Portable, editable graphics from a selected linked SCUMM v6 resource."""

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .scumm_binary import parse_chunks
from .scumm_room_bitmap import _object_frames, _one, object_frame_image, room_background_image
from .scumm_zplane_decode import decode_zplane


def room_graphics_archive(resources, room_number: int, *, walkboxes: bytes | None = None) -> bytes:
    """Bundle the indexed backdrop and every room depth mask, not room logic."""
    rows = tuple(r for r in resources if r.room == room_number and r.in_room)
    backdrop = room_background_image(rows, room_number)
    image = _one(rows, "RMIM").data
    root = _one(parse_chunks(image), "RMIM")
    frame = _one(root.children, "IM00")
    return _graphics_archive(backdrop, "hintergrund.png", image, frame, walkboxes=walkboxes)


def object_graphics_archive(resources, key: str, state: int) -> bytes:
    """Bundle one in-room image with its own depth masks, not the screen overlay."""
    row, _, _, frames = _object_frames(resources, key)
    bitmap = object_frame_image(resources, key, state)
    return _graphics_archive(bitmap, "objektbild.png", row.data, frames[state])


def _graphics_archive(bitmap, filename, data, frame, *, walkboxes=None):
    planes = [c for c in frame.children if c.tag.startswith("ZP")]
    expected = [f"ZP{i:02}" for i in range(1, len(planes) + 1)]
    if [c.tag for c in planes] != expected:
        raise ValueError("Die Tiefenmasken müssen bei ZP01 beginnen und lückenlos sein.")
    png = BytesIO()
    bitmap.save(png, format="PNG")
    archive = BytesIO()
    with ZipFile(archive, "w") as bundle:
        bundle.writestr(ZipInfo(filename), png.getvalue(), compress_type=ZIP_DEFLATED)
        for plane in planes:
            mask = decode_zplane(data[plane.offset:plane.end], *bitmap.size)
            bundle.writestr(ZipInfo(f"{plane.tag}.png"), mask.png(), compress_type=ZIP_DEFLATED)
        if walkboxes is not None:
            bundle.writestr(ZipInfo("laufbereiche.box"), walkboxes, compress_type=ZIP_DEFLATED)
    return archive.getvalue()
