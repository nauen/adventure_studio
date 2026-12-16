"""Generate classic group numbers from Station 7's existing Pilot costume."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_assets import _indexed_bmp
from adventure_studio.scumm_costume import write_costume_sources
from adventure_studio.scumm_costume_tracks import costume_animation_slots
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_toolchain import _tool
from adventure_studio.studio_project import parse_studio_project

SOURCE_DIGEST = "78d3c3c3707920774aeac6d59bc93047741fafa9c5143689b267ff33b52942fd"
GROUPS = {"init": 1, "walk": 2, "stand": 3, "talk_start": 4, "talk_stop": 5, "gesture": 11}


def prepare(archive, compiler, output):
    assert sha256(archive.read_bytes()).hexdigest() == SOURCE_DIGEST
    with ZipFile(archive) as evidence:
        _, raw = parse_studio_project(evidence.read("station-existing.studio.json").decode())
    project = parse_document(raw)
    pilot = next(actor for actor in project.actors if actor.id == "SpeakerPilot")
    prior = next(costume for costume in project.costumes if costume.name == pilot.costume)
    assert {a.name for a in prior.animations} == set(GROUPS)
    assert next(a.index for a in prior.animations if a.name == "walk") == 8
    variant = replace(prior, name="ClassicPilot", animations=tuple(
        replace(anim, index=GROUPS[anim.name]) for anim in prior.animations
    ))
    with TemporaryDirectory() as work:
        root = Path(work)
        source, _ = write_costume_sources(variant, root)
        output = output.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(compiler), "-o", str(output), "-I", str(root), str(source)],
                       cwd=root, check=True, timeout=30)
    assert costume_animation_slots(output.read_bytes()) == tuple(
        group * 4 + direction for group in sorted(GROUPS.values()) for direction in range(4)
    )
    # An unlinked COST uses the bitmap palette selected at compile time. It
    # does not yet contain the linked game's palette remapping. Export its
    # matching source palette as the ordinary indexed BMP input.
    output.with_suffix(".bmp").write_bytes(_indexed_bmp(1, 1, bytes([0]), variant.palette))
    print(f"Compiled original role numbers for Station 7 Pilot: {sha256(output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), _tool(Path(sys.argv[2]).resolve(strict=True), "cost"), Path(sys.argv[3]))
