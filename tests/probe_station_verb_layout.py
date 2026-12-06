"""Use the real v6 verb strip and keys after changing a single control."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click


QUERY = """        case Open:
            printBegin();
            printAt(120,54);
            printLeft();
            print("OPEN COMMAND ACTIVE");
            waitForMessage();
            printBegin();
            return;
        case Pull:
            setCurrentVerb(Open);
            setVerbName("Scan");
            setVerbKey('x');
            redrawVerb();
            return;
        case Close:
            setCurrentVerb(Open);
            setVerbName("Open");
            setVerbKey('o');
            redrawVerb();
            return;
"""
VERB_STRIP = (210, 524, 280, 548)
WITNESS = (428, 287, 692, 320)


def put_query(source):
    start = source.index("    object StatusPanel {")
    end = source.index("    object Technician {", start)
    panel = source[start:end]
    anchor = "        case LookAt:"
    if panel.count(anchor) != 1 or any(f"        case {verb}:" in panel for verb in ("Open", "Pull", "Close")):
        raise ValueError("This probe needs free Open, Pull and Close cases on the status panel")
    return source[:start] + panel.replace(anchor, QUERY + anchor, 1) + source[end:]


def build(upstream, archive):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    seen = []

    def step(argv, *args, **kwargs):
        src = Path(argv[-1])
        if Path(argv[0]).name == "scc" and src.name == "Service.scc":
            src.write_text(put_query(src.read_text(encoding="utf-8")), encoding="utf-8")
            seen.append(src)
        return subprocess.run(argv, *args, **kwargs)

    export_native_project(raw, upstream, archive, runner=step, story_raw=story)
    assert len(seen) == 1, "The probe must affect only the Service compilation"


def observe(output, process):
    def screenshot():
        assert process.poll() is None, "Stock player terminated before a verb could be tested"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, region):
        return sum(ImageChops.difference(first.crop(region), second.crop(region)).convert("L").histogram()[20:])

    def park():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def act(verb):
        click(verb)
        click(PANELS["status"][2])
        park()

    def press(key):
        subprocess.run(["xdotool", "key", key], check=True, timeout=5)
        time.sleep(.16)

    def key_at_panel(key):
        press(key)
        click(PANELS["status"][2])
        park()

    def await_frame(label, predicate):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            seen = screenshot()
            if predicate(seen):
                seen.save(output / f"{label}.png")
                return seen
            time.sleep(.05)
        seen.save(output / f"{label}-missing.png")
        raise AssertionError(f"Native verb state not observed: {label}")

    def command(label, key, *, available):
        baseline = screenshot()
        press("w")
        key_at_panel(key)
        if available:
            seen = await_frame(label, lambda frame: changed(baseline, frame, WITNESS) >= 100)
            await_frame(label + "-clear", lambda frame: changed(baseline, frame, WITNESS) < 20)
            return changed(baseline, seen, WITNESS)
        deadline = time.monotonic() + 2.2
        peak = 0
        while time.monotonic() < deadline:
            peak = max(peak, changed(baseline, screenshot(), WITNESS))
            time.sleep(.045)
        assert peak < 40, f"Old keyboard binding still executes the Open action: {peak}"
        screenshot().save(output / f"{label}.png")
        return peak

    park()
    time.sleep(.4)
    baseline = screenshot()
    original = command("original-o", "o", available=True)
    act((399, 552))
    rename = await_frame("scan-verblabel", lambda frame: changed(baseline, frame, VERB_STRIP) >= 100)
    stale_o = command("old-key-disconnected", "o", available=False)
    new_x = command("new-key-active", "x", available=True)
    act((232, 565))
    # The current verb's highlight may differ; check the underlying label
    # after pressing a neutral Walk key and parking the cursor.
    press("w")
    restored_o = command("original-o-restored", "o", available=True)
    stale_x = command("temporary-key-disconnected", "x", available=False)
    return {"renamed_label_pixels": changed(baseline, rename, VERB_STRIP),
            "old_key_before": original, "old_key_during": stale_o,
            "new_key_during": new_x, "old_key_after": restored_o, "new_key_after": stale_x}


def play(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    service = play_station(game, output / "verb", game / "project.json",
                           service_check_only=True, service_observer=observe)
    assert service["service_check_passed"]
    ends = play_station(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-verb-layout.json").write_text(json.dumps({
        "passed": True, "source_only": True, "marks": service["service_observation"],
        "both_endings_passed": True, "checkpoint_unchanged": True,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest()
                          for name in ("tentacle.000", "tentacle.001")},
    }, indent=2) + "\n")


if __name__ == "__main__":
    {"build": build, "play": play}[sys.argv[1]](*map(Path, sys.argv[2:]))
