"""Checked classic ScummC inputs for a mirrored, layered costume with image advance."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from adventure_studio.scumm_costume import CostumeDirection, CostumeLayerTrack, write_costume_sources
from adventure_studio.scumm_costume_tracks import costume_animation_slots, read_costume_tracks
from adventure_studio.scumm_costume_view import _picture_offsets, read_costume_picture
from adventure_studio.scumm_toolchain import _tool
from test_native_costume_layer_writer import primitive_costume


def base_costume():
    base = primitive_costume()
    walk = replace(base.animations[0], index=2, directions=tuple(
        CostumeDirection(direction, ("Body",), layers=(CostumeLayerTrack("visor", ("Fist",)),))
        for direction in ("W", "S")
    ))
    return replace(base, layer_order=("visor", "body"), animations=(walk,))


def source_variant(source, flip, advance):
    if flip:
        first, rest = source.split("\n", 1)
        assert first.startswith("palette(")
        source = first + "\nflags = FLIP;\n" + rest
    if advance:
        marker = "position = { -4, -4 }"
        assert source.count(marker) == 1
        source = source.replace(marker, marker + ",\n    move = { 6, -3 }")
    return source


def compile_one(compiler, directory, *, flip=False, advance=False):
    directory.mkdir()
    script, _ = write_costume_sources(base_costume(), directory)
    script.write_text(source_variant(script.read_text(), flip, advance))
    target = directory / "fixture.cost"
    subprocess.run([str(compiler), "-o", str(target), "-I", str(directory), str(script)],
                   cwd=directory, check=True, timeout=30)
    return target.read_bytes()


def inspect(raw):
    payload, slots, _ = _picture_offsets(raw)
    result = {"sha256": sha256(raw).hexdigest(),
              "flip_west": not bool(payload[7] & 0x80), "palette_slots": list(slots),
              "directions": {}}
    assert costume_animation_slots(raw) == (8, 10)
    for slot in (8, 10):
        tracks = read_costume_tracks(raw, slot)
        assert tuple(t.limb for t in tracks) == (1, 0)
        layers = []
        for t in tracks:
            index, = t.commands
            pic = read_costume_picture(raw, t.limb, index)
            layers.append({"limb": t.limb, "image_size": [pic.width, pic.height],
                           "position": [pic.x, pic.y], "advance": [pic.advance_x, pic.advance_y],
                           "pixels": sha256(pic.pixels).hexdigest(), "loop": t.loop})
        result["directions"][str(slot)] = layers
    return result


def main():
    compiler = _tool(Path(sys.argv[1]).resolve(strict=True), "cost")
    output = Path(sys.argv[2]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    normal = inspect(compile_one(compiler, output / "normal"))
    flip = inspect(compile_one(compiler, output / "mirrored", flip=True))
    moved = inspect(compile_one(compiler, output / "advance", advance=True))
    combined = inspect(compile_one(compiler, output / "both", flip=True, advance=True))
    assert not normal["flip_west"] and flip["flip_west"] and not moved["flip_west"] and combined["flip_west"]
    assert normal["palette_slots"] == flip["palette_slots"] == moved["palette_slots"] == combined["palette_slots"]
    assert normal["directions"] == flip["directions"]
    assert moved["directions"] == combined["directions"]
    for slot in ("8", "10"):
        a, b = normal["directions"][slot]
        x, y = moved["directions"][slot]
        assert a["advance"] == [0, 0] and x["advance"] == [6, -3]
        assert dict(a, advance=[6, -3]) == x and b == y
    (output / "native-costume-fields.json").write_text(json.dumps({
        "passed": True, "scope": "compiler fields only, no rendering claimed",
        "classic_inputs": {"normal": normal, "mirrored": flip, "advance": moved, "both": combined},
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
