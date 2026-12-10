"""Check an actual pinned sld RNAM directory, isolated from the product UI."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.studio_export import export_native_project
from examples.build_station import EXAMPLE, author_project
from adventure_studio.studio_project import parse_studio_project


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    def named_runner(args, **kw):
        if Path(args[0]).name == "sld":
            args = [args[0], "-write-room-names", *args[1:]]
        return subprocess.run(args, **kw)
    before, after = (output / name for name in ("normal.zip", "named.zip"))
    export_native_project(native, upstream, before, story_raw=story)
    export_native_project(native, upstream, after, runner=named_runner, story_raw=story)
    before_rows, after_rows = inspect_export(before), inspect_export(after)
    assert all(r.room_name is None for r in before_rows)
    names = {r.room:r.room_name for r in after_rows}
    assert "Service" in names.values() and "Reactor" in names.values()
    assert {r.key:r.data for r in before_rows} == {r.key:r.data for r in after_rows}

    def split_index(data):
        decoded = bytes(n ^ 0x69 for n in data)
        return {part.tag: decoded[part.offset:part.end] for part in parse_chunks(decoded)}
    with ZipFile(before) as a, ZipFile(after) as b:
        index_before, index_after = (split_index(z.read("tentacle.000")) for z in (a, b))
        assert index_before.keys() == index_after.keys()
        changed = [key for key, value in index_before.items() if value != index_after[key]]
        assert changed == ["RNAM"]
        assert a.read("tentacle.001") == b.read("tentacle.001")
        game = output / "game"
        game.mkdir()
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(b.read(name))
    (output / "native-room-directory.json").write_text(json.dumps({
        "passed": True, "rooms": names, "changed_index_chunks": changed,
        "named_export_sha256": sha256(after.read_bytes()).hexdigest(),
        "native_001_sha256": sha256((game / "tentacle.001").read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
