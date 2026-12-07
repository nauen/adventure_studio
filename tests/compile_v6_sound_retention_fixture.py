"""Link the two real native pressure sounds in the normal SCUMM v6 export."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from test_v6_sound_retention_fixture import PRESSURE, SAMPLES, retention_fixture


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        saved, assets = retention_fixture(Path(work))
    story, native = parse_studio_project(saved)
    archive = export_native_project(native, compiler, output / "adventure.zip", story_raw=story)
    with ZipFile(archive) as linked:
        game = linked.read("tentacle.001")
        resources = bytes(value ^ 0x69 for value in game)
        index = linked.read("tentacle.000")
    witnessed = {}
    for asset in PRESSURE:
        payload = assets[asset][26:]  # ScummC -voc discards the original 26-byte header.
        assert (len(payload) - 7) == SAMPLES
        assert resources.count(payload) == 1, asset
        witnessed[asset] = {"sample_bytes": SAMPLES, "native_voc_payload_sha256": sha256(payload).hexdigest()}
    (output / "retention-fixture-link.json").write_text(json.dumps({
        "passed": True, "native_payloads": witnessed,
        "linked_sha256": {"tentacle.000": sha256(index).hexdigest(), "tentacle.001": sha256(game).hexdigest()},
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
