"""Isolate ScummC's uppercase room-parameter behavior; not Studio authoring acceptance."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from adventure_studio.scumm_binary import _descendants, parse_chunks
from adventure_studio.scumm_boxedit_compiler import native_boxedit_compiler_files
from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_toolchain import compile_story_game

from test_studio_walkbox_exchange import source
from test_studio_walkbox_native_exchange import extracted


def run(upstream: Path, output: Path) -> dict:
    build = output / "build"
    resources = build / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    raw = source()
    (build / "project.json").write_text(raw, encoding="utf-8")
    export_document(parse_document(raw), resources)
    fixture = read_boxedit(extracted())
    native = native_boxedit_compiler_files(fixture)
    (resources / "Harbor.box").write_bytes(native.boxd)
    (resources / "Harbor.boxm").write_bytes(native.boxm)
    (resources / "Harbor.scal").write_bytes(native.scal)
    path = resources / "Harbor.scc"
    text = path.read_text(encoding="utf-8")
    boxd = '    boxd = "Harbor.box";'
    assert text.count(boxd) == 1
    # Change only the disposable compiler fixture. The Studio integration still
    # has to generate these declarations from the saved model, without edits.
    path.write_text(text.replace(boxd, boxd + '\n    boxm = "Harbor.boxm";\n    scal = "Harbor.scal";'),
                    encoding="utf-8")
    game = compile_story_game(build, upstream, output / "game")
    linked = (game / "tentacle.001").read_bytes()
    decoded = bytes(byte ^ 0x69 for byte in linked)
    expected = (native.boxd, native.boxm, native.scal)
    matching = []
    for room in _descendants(parse_chunks(linked, xor_key=0x69)):
        if room.tag != "ROOM":
            continue
        chunks = [room.find(tag) for tag in ("BOXD", "BOXM", "SCAL")]
        if all(len(items) == 1 for items in chunks):
            actual = tuple(decoded[c.offset:c.end] for (c,) in chunks)
            if actual == expected:
                matching.append(room.offset)
    if len(matching) != 1:
        raise AssertionError(f"Expected exact BOXD, BOXM, SCAL in one linked room; matches: {matching}")
    result = {"matching_room_offset": matching[0], "reserved_zero": fixture.reserved_zero.hex(),
              "chunk_sha256": [sha256(chunk).hexdigest() for chunk in expected]}
    (output / "uppercase-compiler-proof.json").write_text(json.dumps(result, indent=2) + "\n",
                                                          encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
