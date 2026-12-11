"""Diagnostic for native ScummC COST group IDs independent of animateActor."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_costume import write_costume_sources
from adventure_studio.scumm_costume_recovery import recover_costume
from adventure_studio.scumm_costume_tracks import costume_animation_slots, read_costume_tracks
from adventure_studio.scumm_toolchain import _tool
from test_native_costume_layer_writer import primitive_costume


def main():
    compiler = _tool(Path(sys.argv[1]).resolve(strict=True), "cost")
    costume = primitive_costume()
    with TemporaryDirectory() as work:
        root = Path(work)
        source, _ = write_costume_sources(costume, root)
        assert "anim walk @ 8" in source.read_text()
        # This is native source, not a bypass of a Studio validation gate.
        # Keep everything except the group ID identical.
        source.write_text(source.read_text().replace("anim walk @ 8", "anim walk @ 2"))
        target = root / "probe.cost"
        subprocess.run([str(compiler), "-o", str(target), "-I", str(root), str(source)],
                       cwd=root, check=True, timeout=30)
        data = target.read_bytes()
        assert 4 * 2 + 2 in costume_animation_slots(data)
        assert read_costume_tracks(data, 10)[0].commands == (0,)
        try:
            restored = recover_costume(data, costume.palette, "Recovered")
        except ValueError as exc:
            print(f"Native group 2, South slot 10 is valid, but the Studio rejects it: {exc}")
            return 1
        walk = next(a for a in restored.animations if a.index == 2)
        assert tuple(d.direction for d in walk.directions) == ("S",)
        assert walk.directions[0].commands == ("Bild0_0",)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
