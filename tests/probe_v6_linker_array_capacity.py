"""Diagnose stock v6 array-slot exhaustion independently of the editor."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_state_grid import StateGrid
from adventure_studio.scumm_state_lists import StateList
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"


def fixture(list_count=52):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    lists = tuple(StateList(f"CapacityList{i:02d}", f"Capacity List {i}", (i,)) for i in range(1, list_count + 1))
    grids = tuple(StateGrid(f"CapacityGrid{i:02d}", f"Capacity Grid {i}", ((-i,),)) for i in range(1, 51))
    raw = canonical_json(replace(doc, state_lists=lists, state_grids=grids))
    room = next(room for room in doc.rooms if room.name == ROOM)
    roof = room.pixels[4 * room.geometry.room_width + 104]
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Raumfarbe setzen",
                               None, None, None, roof, subtitle="#8ab243")
    return story, set_sequence_condition(raw, f"{ROOM}|{PANEL}|Close", f"var:cell:CapacityList{list_count:02d}:1", list_count,
                                  second_target="var:grid:CapacityGrid50:1:1", second_value=-50)


def witness(output, proc):
    def screen():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    assert not close_rgb(screen().getpixel((400, 192)), (138, 178, 67), 10)
    _click(232, 565)
    time.sleep(.2)
    _click(*PANELS["status"][2])
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
    stop = time.monotonic() + 8
    while time.monotonic() < stop:
        actual = screen()
        if close_rgb(actual.getpixel((400, 192)), (138, 178, 67), 10):
            actual.save(output / "more-than-100-array-slots.png")
            return {"last_list_and_grid_read": True}
        time.sleep(.15)
    actual.save(output / "array-values-missing.png")
    raise AssertionError("Native last-list and last-grid values were not observed")


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    _, raw = fixture()
    old = output / "default"
    old.mkdir()
    bundle = output / "expanded.zip"

    observed = {}

    def link_twice(args, **kw):
        if Path(args[0]).name != "sld":
            return subprocess.run(args, **kw)
        default = list(args)
        flag = args.index("-max-array")
        observed["array_table"] = int(args[flag + 1])
        del default[flag:flag+2]
        subprocess.run(default, **kw)
        target = Path(args[args.index("-o") + 1])
        for suffix in (".000", ".001"):
            (old / ("tentacle" + suffix)).write_bytes(target.with_suffix(suffix).read_bytes())
        return subprocess.run(args, **kw)

    export_native_project(raw, compiler, bundle, runner=link_twice)
    game = output / "expanded"
    game.mkdir(exist_ok=True)
    with ZipFile(bundle) as z:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(z.read(name))
            if not name.startswith("tentacle."):
                (old / name).write_bytes(z.read(name))
    assert (old / "tentacle.001").read_bytes() == (game / "tentacle.001").read_bytes()

    def index(path):
        data = bytes(value ^ 0x69 for value in (path / "tentacle.000").read_bytes())
        return {part.tag: data[part.offset:part.end] for part in parse_chunks(data)}

    a, b = index(old), index(game)
    assert a.keys() == b.keys() and [key for key in a if a[key] != b[key]] == ["MAXS"]
    assert int.from_bytes(a["MAXS"][16:18], "little") == 100
    assert int.from_bytes(b["MAXS"][16:18], "little") == observed["array_table"]

    failed = output / "default-runtime"
    try:
        play_station(old, failed, old / "project.json", service_check_only=True, service_observer=witness)
    except (AssertionError, RuntimeError):
        log = (failed / "scummvm.log").read_text(errors="replace")
        assert "Out of array pointers, 100 max" in log, log[-3000:]
    else:
        raise AssertionError("Expected the old slot table to exhaust at startup")
    seen = play_station(game, output / "expanded-runtime", game / "project.json",
                        service_check_only=True, service_observer=witness)
    assert seen["service_check_passed"] and seen["service_observation"]["last_list_and_grid_read"]
    (output / "native-array-capacity-source-proof.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "authored_lists": 52, "authored_grids": 50,
        "baseline_error": "Out of array pointers, 100 max", "expanded_array_table": observed["array_table"],
        "changed_index_chunks": ["MAXS"], "same_001": True, "last_list_and_grid_read": True,
        "archive_sha256": sha256(bundle.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
