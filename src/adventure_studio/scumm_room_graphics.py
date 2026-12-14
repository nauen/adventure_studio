"""Portable, editable background graphics from a selected linked SCUMM v6 room."""

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .scumm_binary import parse_chunks
from .scumm_room_bitmap import _one, room_background_image
from .scumm_zplane_decode import decode_zplane


def room_graphics_archive(resources, room_number: int) -> bytes:
    """Bundle the indexed backdrop and every room depth mask, not room logic."""
    rows = tuple(r for r in resources if r.room == room_number and r.in_room)
    backdrop = room_background_image(rows, room_number)
    image = _one(rows, "RMIM").data
    root = _one(parse_chunks(image), "RMIM")
    frame = _one(root.children, "IM00")
    planes = [c for c in frame.children if c.tag.startswith("ZP")]
    expected = [f"ZP{i:02}" for i in range(1, len(planes) + 1)]
    if [c.tag for c in planes] != expected:
        raise ValueError("Die Tiefenmasken des Raums müssen bei ZP01 beginnen und lückenlos sein.")
    png = BytesIO()
    backdrop.save(png, format="PNG")
    archive = BytesIO()
    with ZipFile(archive, "w") as bundle:
        bundle.writestr(ZipInfo("hintergrund.png"), png.getvalue(), compress_type=ZIP_DEFLATED)
        for plane in planes:
            mask = decode_zplane(image[plane.offset:plane.end], *backdrop.size)
            bundle.writestr(ZipInfo(f"{plane.tag}.png"), mask.png(), compress_type=ZIP_DEFLATED)
    return archive.getvalue()
