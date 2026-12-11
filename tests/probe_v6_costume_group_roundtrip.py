"""Compile, import, edit and recompile standard and custom COST group numbers."""
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_costume import write_costume_sources
from adventure_studio.scumm_costume_recovery import recover_costume
from adventure_studio.scumm_costume_tracks import costume_animation_slots, read_costume_tracks
from adventure_studio.scumm_costume_view import read_costume_picture
from adventure_studio.scumm_toolchain import _tool
from test_native_costume_layer_writer import primitive_costume


def compile_costume(compiler, costume, directory):
    directory.mkdir()
    source, _ = write_costume_sources(costume, directory)
    target = directory / "probe.cost"
    subprocess.run([str(compiler), "-o", str(target), "-I", str(directory), str(source)],
                   cwd=directory, check=True, timeout=30)
    return target.read_bytes()


def main():
    compiler = _tool(Path(sys.argv[1]).resolve(strict=True), "cost")
    costume = primitive_costume()
    walk, gesture = costume.animations
    pose = replace(gesture.directions[0], commands=("Body", "Signal"))
    costume = replace(costume, animations=(replace(walk, index=2),
                      replace(gesture, directions=(pose,), index=11)))
    with TemporaryDirectory() as work:
        root = Path(work)
        before = compile_costume(compiler, costume, root / "input")
        recovered = recover_costume(before, costume.palette, "Recovered")
        assert [(a.name, a.index) for a in recovered.animations] == [("walk", 2), ("Animation11", 11)]
        walk, custom = recovered.animations
        edited = replace(recovered, animations=(walk, replace(custom, directions=(
            replace(custom.directions[0], commands=custom.directions[0].commands[::-1]),))))
        after = compile_costume(compiler, edited, root / "output")
        assert costume_animation_slots(before) == costume_animation_slots(after) == (10, 46)
        for slot in (10, 46):
            prior, = read_costume_tracks(before, slot)
            new, = read_costume_tracks(after, slot)
            a = tuple(read_costume_picture(before, prior.limb, c).pixels for c in prior.commands)
            b = tuple(read_costume_picture(after, new.limb, c).pixels for c in new.commands)
            assert a == (b if slot == 10 else b[::-1])
            assert prior.loop == new.loop
        assert costume_animation_slots(compile_costume(compiler, primitive_costume(), root / "legacy")) == (34, 98)
    print("Classic group 2 and custom group 11 preserved; only group 11 was reversed.")


if __name__ == "__main__":
    main()
