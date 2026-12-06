"""Generate a small original two-layer costume for the next preview check."""

from pathlib import Path
import subprocess

from adventure_studio.scumm_assets import _indexed_bmp

# The example intentionally changes each layer independently. HIDE on a
# previously drawn layer must not accidentally clear or restart the other.
PROGRAM = """
palette([16-47]);
picture Body = { path = "body.bmp", position = { -4, -4 } };
picture Panel = { path = "panel.bmp", position = { -1, -3 } };
picture Arm = { path = "arm.bmp", position = { -2, -3 } };
limb overlay;
limb body;
anim stand @ 12 = {
    S = { body(Body), overlay(Panel, Arm) };
};
anim walk @ 8 = {
    S = { body(Body), overlay(HIDE) };
};
anim gesture @ 24 = {
    S = { overlay(SHOW) };
};
"""


def compile_multilayer_fixture(cost_compiler: Path, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    colors = ((0, 0, 0), (253, 115, 18), (62, 208, 220)) + ((0, 0, 0),) * 29
    for name, width, height, indices in (
        ("body", 8, 8, bytes([1]) * 64),
        ("panel", 3, 5, bytes([2]) * 15),
        ("arm", 5, 5, bytes(2 if x == 0 or y == 0 else 0 for y in range(5) for x in range(5))),
    ):
        (directory / f"{name}.bmp").write_bytes(_indexed_bmp(width, height, indices, colors))
    source = directory / "layers.scost"
    source.write_text(PROGRAM, encoding="utf-8")
    target = directory / "layers.cost"
    subprocess.run([str(cost_compiler), "-o", target.name, source.name],
                   cwd=directory, check=True, timeout=30)
    assert target.read_bytes()[:4] == b"COST"
    return target
