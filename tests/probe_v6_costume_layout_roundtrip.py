"""Recompile the retained classic COST with changed front-layer position."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from adventure_studio.scumm_costume import write_costume_sources
from adventure_studio.scumm_costume_recovery import recover_costume
from adventure_studio.scumm_toolchain import _tool
from probe_v6_costume_flags_and_advance import base_costume, inspect


def main():
    upstream, resource, output = (Path(s).resolve() for s in sys.argv[1:])
    output.mkdir(parents=True, exist_ok=True)
    compiler = _tool(upstream, "cost")
    original_data = resource.read_bytes()
    source = inspect(original_data)
    assert source["flip_west"]
    recovered = recover_costume(original_data, base_costume().palette, "EditableLayout")
    assert recovered.mirror_west
    front = next(f for f in recovered.frames if f.id == "Bild0_0")
    rear = next(f for f in recovered.frames if f.id == "Bild1_0")
    assert (rear.advance_x, rear.advance_y) == (6, -3)
    edited = replace(recovered, frames=tuple(replace(f, offset_x=f.offset_x+4) if f is front else f
                                              for f in recovered.frames))
    scost, _ = write_costume_sources(edited, output)
    native = output / "edited.cost"
    subprocess.run([str(compiler), "-o", str(native), "-I", str(output), str(scost)],
                   cwd=output, check=True, timeout=30)
    observed = inspect(native.read_bytes())
    assert observed["flip_west"] and observed["palette_slots"] == source["palette_slots"]
    for slot in ("8", "10"):
        body_before, face_before = source["directions"][slot]
        body_after, face_after = observed["directions"][slot]
        assert body_before == body_after
        x, y = face_before["position"]
        assert face_after == dict(face_before, position=[x+4, y])
    (output / "recovered-costume-layout.json").write_text(json.dumps({
        "passed": True, "source_sha256": sha256(original_data).hexdigest(),
        "result_sha256": sha256(native.read_bytes()).hexdigest(), "west_spiegelung": True,
        "retained_advance": [6, -3], "changed_foreground_x": 4,
        "scope": "editable asset model, before Studio project roundtrip or game replay",
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
