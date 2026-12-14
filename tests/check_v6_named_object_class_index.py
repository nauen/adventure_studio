"""Diagnostic: the pinned linker writes authored classes into classic DOBJ."""
from collections import Counter
import json
from pathlib import Path
import struct
import sys

from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture
from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_project import GameDocument, canonical_json, export_document, parse_document
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_sequences import author_object_starting_classes, create_object_class


def index_class_masks(path):
    raw = path.read_bytes()
    block, = (chunk for chunk in parse_chunks(raw, xor_key=0x69) if chunk.tag == "DOBJ")
    data = bytes(byte ^ 0x69 for byte in raw[block.offset + 8:block.end])
    count, = struct.unpack_from("<H", data)
    if len(data) != 2 + count * 5:
        raise AssertionError("Expected packed classic owner/state and a 32-bit mask for every object")
    return struct.unpack_from(f"<{count}I", data, 2 + count)


def run(upstream, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    before = canonical_json(GameDocument("NamedClasses", (scrolling_fixture(), destination_fixture())))
    after, common = create_object_class(before, "Prüfpflichtig")
    after, fragile = create_object_class(after, "Zerbrechlich")
    after = author_object_starting_classes(after, "Harbor", "Key", [common, fragile])
    after = author_object_starting_classes(after, "Cellar", "Stairs", [common])
    masks = []
    for label, raw in (("before", before), ("after", after)):
        build = evidence / label
        build.mkdir()
        (build / "project.json").write_text(raw, encoding="utf-8")
        export_document(parse_document(raw), build / "resources")
        linked = compile_story_game(build, upstream, build / "game")
        masks.append(index_class_masks(linked / "tentacle.000"))
    a, b = masks
    differences = [(obj, old, new) for obj, (old, new) in enumerate(zip(a, b, strict=True)) if old != new]
    expected = Counter({(1, 1 | (1 << (common - 1)) | (1 << (fragile - 1))): 1,
                        (0, 1 << (common - 1)): 1})
    if Counter((old, new) for _, old, new in differences) != expected:
        raise AssertionError(f"Native object classes changed incorrectly: {differences}")
    (evidence / "dobj-comparison.json").write_text(
        json.dumps({"native_slots": [common, fragile], "changed_object_masks": differences}, indent=2) + "\n",
        encoding="utf-8")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
