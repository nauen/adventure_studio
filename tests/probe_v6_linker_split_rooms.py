"""Compare the original compile's real sld -rooms bytes to packaged room blocks."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from adventure_studio.scumm_export_inspection import read_export_archive
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project


def run(upstream, output):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    split = output / "sld"
    split.mkdir()
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def dual_link(args, **kw):
        result = subprocess.run(args, **kw)
        if Path(args[0]).name == "sld":
            other = list(args)
            other[other.index("-o") + 1] = str(split / "tentacle")
            subprocess.run([other[0], "-rooms", *other[1:]], **kw)
        return result

    bundle = output / "normal.zip"
    export_native_project(raw, upstream, bundle, runner=dual_link, story_raw=story, write_room_names=True)
    imported = read_export_archive(bundle)
    assert {room.room for room in imported.rooms} == {1, 2, 3, 4, 5}
    assert sorted(p.name for p in split.iterdir()) == sorted(room.filename for room in imported.rooms)
    extracted = output / "inspector"
    extracted.mkdir()
    report = {}
    for room in imported.rooms:
        assert (split / room.filename).read_bytes() == room.data, room.room
        (extracted / room.filename).write_bytes(room.data)
        report[room.filename] = {"room": room.room, "name": room.room_name,
                                 "sha256": sha256(room.data).hexdigest()}
    assert report["tentacle-004.lflf"]["name"] == "Service"
    (output / "split-rooms.json").write_text(json.dumps({
        "passed": True, "rooms": report, "archive_sha256": sha256(bundle.read_bytes()).hexdigest(),
        "native_debug_not_playable": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
