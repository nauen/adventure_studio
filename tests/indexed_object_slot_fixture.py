"""Generate two visually identical Lighthouse note images with different exact indices."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_indexed_palette import IndexedArtwork
from adventure_studio.studio_project import parse_studio_project

ROOM = "Harbor"
OBJECT = "HarborNote"
ACCEPTED_PROJECT = "ffd309a8aff9b73a2499d63ff2bc5b7b341ca87bb306904447fe73074884af37"


@dataclass(frozen=True)
class ExactObjectSlotFixture:
    background: IndexedArtwork
    note_a: IndexedArtwork
    note_b: IndexedArtwork
    bad_note: IndexedArtwork
    original_index: int
    alias_index: int


def create(raw) -> ExactObjectSlotFixture:
    """Preserve exactly the room, border and displayed art while changing the pixel slots."""
    doc = parse_document(raw)
    room = next(r for r in doc.rooms if r.name == ROOM)
    note = next(h for h in room.hotspots if h.id == OBJECT)
    if (note.width, note.height) != (16,16) or note.sprite_pixels is None:
        raise ValueError("This controlled test expects the exact Lighthouse note.")
    border, interior = note.sprite_pixels[0], note.sprite_pixels[17]
    if interior == border or note.sprite_pixels.count(interior) != 196:
        raise ValueError("The exact Lighthouse note must contain 196 interior pixels.")
    alias = len(room.palette)
    if not 0 <= alias <= 255:
        raise ValueError("The fixture needs one genuinely unused palette index, not a reclaimed one.")
    palette = (*room.palette, room.palette[interior])
    background = IndexedArtwork(room.geometry.room_width, room.geometry.room_height, palette, room.pixels)

    def alternate(parity):
        return bytes(alias if index == interior and (i//note.width+i%note.width)%2 == parity else index
                     for i,index in enumerate(note.sprite_pixels))

    a = IndexedArtwork(note.width,note.height,palette,alternate(0))
    b = IndexedArtwork(note.width,note.height,palette,alternate(1))
    invalid_color = tuple(255-v for v in palette[alias])
    bad = IndexedArtwork(note.width,note.height,(*palette[:-1],invalid_color),a.indices)
    if not (a.indices.count(interior) == b.indices.count(interior) == 98
            and a.indices.count(alias) == b.indices.count(alias) == 98):
        raise AssertionError("Two equal interior sets are required.")
    return ExactObjectSlotFixture(background,a,b,bad,interior,alias)


def exact_png(artwork):
    image = Image.frombytes("P", (artwork.width,artwork.height), artwork.indices)
    image.putpalette(bytes(channel for color in artwork.palette for channel in color))
    output = BytesIO()
    image.save(output,format="PNG")
    return output.getvalue()


def run(source, output):
    data = source.read_bytes()
    if sha256(data).hexdigest() != ACCEPTED_PROJECT:
        raise ValueError("Use the exact original browser-reopened Lighthouse project.")
    _, raw = parse_studio_project(data.decode())
    fixture = create(raw)
    output.mkdir(parents=True,exist_ok=True)
    for name in ("background","note_a","note_b","bad_note"):
        (output/f"{name}.bmp").write_bytes(getattr(fixture,name).bmp())
        if name != "background":
            (output/f"{name}.png").write_bytes(exact_png(getattr(fixture,name)))
    (output/"slots.json").write_text(json.dumps({
        "source_sha256": ACCEPTED_PROJECT, "room":ROOM, "object":OBJECT,
        "original_index":fixture.original_index, "alias_index":fixture.alias_index,
        "varied_pixels":196, "each_index_count":98, "unchanged_border":60
    },indent=2)+"\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
