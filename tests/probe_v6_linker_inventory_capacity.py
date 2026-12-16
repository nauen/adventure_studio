"""One real compile; compare only the native 20-slot and explicit larger index."""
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

from adventure_studio.scumm_assets import RoomHotspot
from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_inventory_capacity import inventory_link_options
from adventure_studio.scumm_native_predicates import INVENTORY_COUNT_TARGET
from adventure_studio.scumm_project import canonical_json, parse_document
from adventure_studio.scumm_station_probe import PANELS, _click, close_rgb, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from examples.build_station import EXAMPLE, author_project

ROOM, PANEL = "Service", "StatusPanel"


def fixture():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    doc = parse_document(raw)
    items = tuple(RoomHotspot(f"KitSample{i:02d}", f"Kit item {i}", "Unpacked from the kit.",
                              40 + i * 8, 119, 8, 8, pickup=True, sprite_pixels=bytes([1] * 64))
                  for i in range(1, 22))
    doc = replace(doc, rooms=tuple(replace(room, hotspots=(*room.hotspots, *items))
                                   if room.name == ROOM else room for room in doc.rooms))
    raw = canonical_json(doc)
    for item in items:
        raw = append_sequence_step(raw, ROOM, PANEL, "Pull", "Gegenstand aufnehmen",
                                   None, None, item.id, None)
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Raumfarbe setzen",
                               None, None, None, 9, subtitle="#8ab243")
    raw = set_sequence_condition(raw, f"{ROOM}|{PANEL}|Close", INVENTORY_COUNT_TARGET, 21, ">=")
    return story, raw


def trigger(verb):
    pos = {"Pull": (420, 562), "Close": (232, 565)}
    _click(*pos[verb])
    time.sleep(.2)
    _click(*PANELS["status"][2])
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)


def witness(output, proc, *, sample=(400, 192), prior_after_pickup=None):
    def frame():
        assert proc.poll() is None, "Stock ScummVM cannot hold all selected inventory objects."
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
    assert not close_rgb(frame().getpixel(sample), (138,178,67), 10)
    trigger("Close")
    time.sleep(.6)
    assert not close_rgb(frame().getpixel(sample), (138,178,67), 10)
    trigger("Pull")
    time.sleep(.5)
    if prior_after_pickup is not None:
        deadline = time.monotonic() + 8
        while not close_rgb(frame().getpixel(sample), prior_after_pickup, 10):
            assert time.monotonic() < deadline, "The original inventory icon color did not appear"
            time.sleep(.15)
        frame().save(output / "inventory-before-count-condition.png")
    trigger("Close")
    stop = time.monotonic() + 8
    while time.monotonic() < stop:
        actual = frame()
        if close_rgb(actual.getpixel(sample), (138,178,67), 10):
            actual.save(output / "more-than-twenty-held.png")
            return {"at_least_21_held": True}
        time.sleep(.15)
    actual.save(output / "inventory-result-missing.png")
    raise AssertionError("The actual inventory count did not satisfy the 21-item rule.")


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = fixture()
    plan = inventory_link_options(parse_document(raw).rooms)
    assert bool(plan) and int(plan[1]) >= 21
    stock = output / "default"
    stock.mkdir()
    bundle = output / "expanded.zip"

    def link_twice(args, **kw):
        if Path(args[0]).name != "sld":
            return subprocess.run(args, **kw)
        default_args = list(args)
        if "-max-inventory" in default_args:
            index = default_args.index("-max-inventory")
            del default_args[index:index + 2]
        subprocess.run(default_args, **kw)
        target = Path(args[args.index("-o") + 1])
        for suffix in (".000", ".001"):
            (stock / ("tentacle" + suffix)).write_bytes(target.with_suffix(suffix).read_bytes())
        return subprocess.run([args[0], *plan, *default_args[1:]], **kw)

    # Exercise the native editor's validated model without regenerating
    # Story-only objects. Story reachability of independent optional
    # pickups is a separate blocker, not a linker- or file-format limit.
    export_native_project(raw, compiler, bundle, runner=link_twice)
    game = output / "expanded"
    game.mkdir(exist_ok=True)
    with ZipFile(bundle) as z:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            if name in z.namelist():
                (game / name).write_bytes(z.read(name))
                if not name.startswith("tentacle."):
                    (stock / name).write_bytes(z.read(name))
    assert (stock / "tentacle.001").read_bytes() == (game / "tentacle.001").read_bytes()

    def index(path):
        data = bytes(value ^ 0x69 for value in (path / "tentacle.000").read_bytes())
        return {part.tag: data[part.offset:part.end] for part in parse_chunks(data)}
    a, b = index(stock), index(game)
    assert a.keys() == b.keys() and [key for key in a if a[key] != b[key]] == ["MAXS"]
    assert int.from_bytes(a["MAXS"][24:26], "little") == 20
    assert int.from_bytes(b["MAXS"][24:26], "little") == int(plan[1])

    old_trace = output / "default-runtime"
    try:
        play_station(stock, old_trace, stock / "project.json", service_check_only=True, service_observer=witness)
    except (AssertionError, RuntimeError):
        log = (old_trace / "scummvm.log").read_text(errors="replace")
        assert "Inventory full, 20 max items" in log, log[-3000:]
    else:
        raise AssertionError("Expected the old 20-slot table to fail at the native inventory boundary.")

    result = play_station(game, output / "expanded-runtime", game / "project.json", service_check_only=True, service_observer=witness)
    assert result["service_check_passed"] and result["service_observation"]["at_least_21_held"]
    (output / "native-inventory-capacity-source-proof.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "old_native_error": "Inventory full, 20 max items",
        "expanded_max_inventory": int(plan[1]), "changed_index_chunks": ["MAXS"], "same_001": True,
        "at_least_21_held": True, "archive_sha256": sha256(bundle.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
