"""Engine-only feasibility: measure native virtual-screen repartitioning.

Replaces one unique generated delay in a throwaway fixture before compilation.
Never use this build as evidence of Studio authoring or of exact product code.
"""
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as lighthouse
from adventure_studio.scumm_launch import door_center
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_lighthouse import EXAMPLE, author_project

STAGE_TOP = 184
BAND = (212, STAGE_TOP + 6, 430, STAGE_TOP + 28)
MID = (212, STAGE_TOP + 84, 430, STAGE_TOP + 166)
MARKER = "delaySeconds(8);"


def wrap_compiler(output, command, **kwargs):
    # The runner sees the exact generated source path; use neither a modified
    # compiler nor a modified interpreter. Confine the change to this probe.
    path = Path(command[-1])
    if path.name in ("Harbor.scc", "Harbor.compiler.scc"):
        source = path.read_text(encoding="utf-8")
        assert source.count(MARKER) == 1, "Expected one unique Harbor probe slot"
        source = source.replace(MARKER, "\n            ".join((
            "setScreen(16, 136);", "fadeIn(0);", "delaySeconds(4);",
            "setScreen(0, 144);", "fadeIn(0);",
        )), 1)
        path.write_text(source, encoding="utf-8")
        (output / "engine-probe-Harbor.scc").write_text(source, encoding="utf-8")
    return subprocess.run(command, **kwargs)


def observer(output, process, _note):
    def take():
        assert process.poll() is None, "ScummVM stopped during the view probe"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def changed(first, second, box):
        return ImageChops.difference(first.crop(box), second.crop(box)).getbbox() is not None

    def wait(label, condition):
        until = time.monotonic() + 16
        while time.monotonic() < until:
            img = take()
            if condition(img):
                img.save(output / f"scummvm-{label}.png")
                return img
            time.sleep(.10)
        img.save(output / f"scummvm-{label}-missing.png")
        raise AssertionError(f"Native virtual-screen image did not reach {label}")

    base = take()
    base.save(output / "scummvm-playfield-original.png")
    assert any(max(rgb) > 25 for rgb in base.crop(BAND).getdata()), "Original stage lacks upper artwork"
    target = door_center(output, "reward-repeated")
    _click(414, 534)
    time.sleep(.25)
    subprocess.run(["xdotool", "mousemove", *map(str, target), "sleep", ".15",
                    "click", "1", "mousemove", "10", "10"], check=True, timeout=5)

    def partitioned(img):
        band = img.crop(BAND)
        return all(max(rgb) <= 10 for rgb in band.getdata()) and any(
            max(rgb) > 25 for rgb in img.crop(MID).getdata())

    shift = wait("playfield-repartitioned", partitioned)
    restore = wait("playfield-restored", lambda img: not changed(base, img, BAND)
                   and not changed(base, img, MID))
    assert changed(base, shift, BAND) and not changed(base, restore, BAND)
    return {"upper_band_changed": True, "mid_screen_not_blank": True, "background_restored": True}


def run(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, "Harbor", "Door", "Push", "Warten", None, None, None, 8)
    archive = export_native_project(raw, compiler, output / "engine-probe.zip",
                                    runner=partial(wrap_compiler, output), story_raw=story)
    assert (output / "engine-probe-Harbor.scc").is_file(), "The compiler never received the calibration script"
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "story.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    replay = lighthouse(game, output / "playback", reward_rgb=(255, 220, 75),
                        bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                        lighthouse_before_note_observer=observer)
    endings = [replay["uninterrupted_native_ending_exit_code"], replay["loaded_native_ending_exit_code"]]
    assert replay["passed"] and endings == [0, 0]
    (output / "engine-playfield-report.json").write_text(json.dumps({
        "engine_only": True, "passed": True, "ending_exit_codes": endings,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **replay["harbor_note_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
