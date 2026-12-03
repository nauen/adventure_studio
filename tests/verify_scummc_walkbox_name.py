"""Use the real ScummC link step to check a named Studio box, including UTF-8 bytes."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from adventure_studio.scumm_binary import _descendants, parse_chunks
from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_walkbox_naming import name_room_walkbox

from test_studio_walkbox_exchange import source


NAME = "Südgang"


def linked_room_chunks(raw):
    plain = bytes(byte ^ 0x69 for byte in raw)
    candidates = []
    for room in _descendants(parse_chunks(raw, xor_key=0x69)):
        if room.tag != "ROOM":
            continue
        chunks = [room.find(tag) for tag in ("BOXD", "BOXM", "SCAL")]
        if not all(len(matches) == 1 for matches in chunks):
            continue
        box, = chunks[0]
        if box.size != 70:
            continue
        d = read_boxedit(plain[box.offset:box.end])
        if tuple(item.corners[0] for item in d.boxes) == ((20, 80), (100, 80)):
            candidates.append(tuple(plain[c.offset:c.end] for (c,) in chunks))
    if len(candidates) != 1:
        raise AssertionError(f"Expected only the named-room geometry in the native link; got {len(candidates)}")
    return candidates[0]


def run(upstream: Path, output: Path) -> dict:
    original = source()
    results = {}
    chunks = {}
    for label, raw in (("original", original),
                       ("named", name_room_walkbox(original, "Harbor", 2, NAME))):
        session = output / label
        build = session / "build"
        resources = build / "resources"
        resources.mkdir(parents=True, exist_ok=True)
        (build / "project.json").write_text(raw, encoding="utf-8")
        export_document(parse_document(raw), resources)
        authored = read_boxedit((resources / "Harbor.box").read_bytes())
        expected = NAME.encode("utf-8") if label == "named" else b""
        assert authored.boxes[1].name == expected
        native = compile_story_game(build, upstream, session / "game")
        chunks[label] = linked_room_chunks((native / "tentacle.001").read_bytes())
        results[label] = {"name_hex": authored.boxes[1].name.hex(),
                          "linked_chunks_sha256": [sha256(chunk).hexdigest() for chunk in chunks[label]]}
    if chunks["original"] != chunks["named"]:
        raise ValueError("A box label altered the linked runtime walkbox geometry, routes, or scale.")
    (output / "native-walkbox-name.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
