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

from adventure_studio.scumm_dialogue_probe import _push_terminal, run as lighthouse
from adventure_studio.scumm_launch import door_center
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_lighthouse import EXAMPLE, author_project

STAGE_TOP = 184
ART = (230, STAGE_TOP + 42, 405, STAGE_TOP + 160)
SHIFTED_ART = tuple(v + (32 if i % 2 else 0) for i, v in enumerate(ART))
VERBS = (208, 501, 470, 578)
MARKER = "delaySeconds(8);"


def wrap_compiler(output, command, **kwargs):
    # The runner sees the exact generated source path; use neither a modified
    # compiler nor a modified interpreter. Confine the change to this probe.
    path = Path(command[-1])
    if path.name in ("Harbor.scc", "Harbor.compiler.scc"):
        source = path.read_text(encoding="utf-8")
        assert source.count(MARKER) == 1, "Expected one unique Harbor probe slot"
        source = source.replace(MARKER, "\n            ".join((
            'dbgPrintBegin(); dbgPrint("PLAYFIELD_PUSH_ENTER");',
            "setScreen(16, 136);", "fadeIn(0);",
            'dbgPrintBegin(); dbgPrint("PLAYFIELD_SHIFT_ACTIVE");', "delaySeconds(6);",
            "setScreen(0, 144);", "fadeIn(0);",
            "ResRoom::showVerbs(0); ResRoom::showVerbs(1);",
            'dbgPrintBegin(); dbgPrint("PLAYFIELD_RESTORE_DONE");',
        )), 1)
        path.write_text(source, encoding="utf-8")
        (output / "engine-probe-Harbor.scc").write_text(source, encoding="utf-8")
    return subprocess.run(command, **kwargs)


def observer(output, process, _note):
    def take():
        assert process.poll() is None, "ScummVM stopped during the view probe"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def image_error(left, right):
        differences = ImageChops.difference(left, right)
        return sum(i % 256 * count for i, count in enumerate(differences.histogram()))

    def wait_marked(label, marker, earlier=None):
        until = time.monotonic() + 16
        while time.monotonic() < until:
            img = take()
            logs = (output / "scummvm.log").read_text(errors="replace")
            if marker in logs:
                assert earlier is None or logs.index(earlier) < logs.index(marker)
                time.sleep(.25)  # let the freshly drawn buffers reach SDL
                img = take()
                img.save(output / f"scummvm-{label}.png")
                return img
            time.sleep(.10)
        img.save(output / f"scummvm-{label}-missing.png")
        raise AssertionError(f"Native script did not log {marker}")

    base = take()
    base.save(output / "scummvm-playfield-original.png")
    _push_terminal(*door_center(output, "reward-repeated"))
    shift = wait_marked("playfield-repartitioned", "PLAYFIELD_SHIFT_ACTIVE", "PLAYFIELD_PUSH_ENTER")
    restore = wait_marked("playfield-restored", "PLAYFIELD_RESTORE_DONE", "PLAYFIELD_SHIFT_ACTIVE")
    same_site = image_error(base.crop(ART), shift.crop(ART))
    moved_16 = image_error(base.crop(ART), shift.crop(SHIFTED_ART))
    restore_error = image_error(base.crop(ART), restore.crop(ART))
    verb_crop = restore.crop(VERBS)
    purple_pixels = sum(r > 86 and g < 95 and b > 110 for r, g, b in verb_crop.getdata())
    result = {"same_site_error": same_site, "shifted_16_error": moved_16,
              "restoration_error": restore_error, "restored_purple_verb_pixels": purple_pixels}
    (output / "playfield-measurements.json").write_text(json.dumps(result, indent=2) + "\n")
    assert same_site > 0 and moved_16 == 0, f"Native art was not shifted 16 rows: {result}"
    assert restore_error == 0 and purple_pixels > 100, f"Stage layout or verbs not restored: {result}"
    return result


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
