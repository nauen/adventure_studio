"""One stock replay separates debug and modal text from stored layout registers."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageGrab

from adventure_studio.scumm_room_notice import DEBUG_CHECKPOINT_KIND, MODAL_TEXT_KIND
from adventure_studio.scumm_station_probe import PANELS, _click, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, compose_story_project
from examples.build_station import EXAMPLE, author_project

MARKER = "LAYOUT REGISTER CHECK"
BANNER = "CHECK THE CONSOLE"
BODY = (393, 347, 629, 369)


def assemble(upstream, output, altered):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    for kind, text in ((DEBUG_CHECKPOINT_KIND, MARKER), (MODAL_TEXT_KIND, BANNER)):
        raw = append_sequence_step(raw, "Service", "StatusPanel", "Close", kind,
                                   None, None, None, None, subtitle=text)
    archive = output / ("opposite-defaults.zip" if altered else "normal.zip")
    instrumented = False

    def compiler(args, **kw):
        nonlocal instrumented
        if altered and Path(args[0]).name == "scc" and Path(args[-1]).name == "Service.scc":
            source = Path(args[-1])
            text = source.read_text()
            for channel, marker in (("dbgPrint", MARKER), ("sysPrint", BANNER)):
                authored = f'{channel}Begin();\n            {channel}("{marker}");'
                assert text.count(authored) == 1, (channel, [line for line in text.splitlines() if channel in line])
                # All setters really reach ScummC. Use an extreme position,
                # one-pixel clipping and a different color; commit the
                # registers via native End then reload them via Begin.
                commands = ("Begin()", "Left()", "At(13,88)", "Color(2)", "Clipped(1)",
                            "Center()", "Overhead()", "Mumble()", "End()", "Begin()", f'("{marker}")')
                text = text.replace(authored, ";\n            ".join(channel + suffix for suffix in commands) + ";")
            (output / "Service-instrumented.scc").write_text(text)
            source.write_text(text)
            instrumented = True
        return subprocess.run(args, **kw)

    export_native_project(compose_story_project(story, raw), upstream, archive, runner=compiler, story_raw=story)
    assert instrumented == altered
    game = output / ("altered" if altered else "normal")
    game.mkdir()
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    return game, archive


def witness(output, proc):
    def screen():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def ink(image):
        return sum(r > 220 and g > 175 and b < 115 for r, g, b in image.crop(BODY).getdata())

    baseline = screen()
    assert ink(baseline) < 10
    _click(232, 565)
    time.sleep(.2)
    _click(*PANELS["status"][2])
    subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(name, check):
        stop = time.monotonic() + 8
        while time.monotonic() < stop:
            actual = screen()
            if check(actual):
                actual.save(output / f"{name}.png")
                return actual
            time.sleep(.06)
        actual.save(output / f"{name}-failed.png")
        raise AssertionError(f"Native {name} state not observed")

    shown = await_frame("modal-before-return", lambda f: ink(f) >= 100)
    time.sleep(.6)
    held = screen()
    assert ImageChops.difference(held.crop(BODY), shown.crop(BODY)).getbbox() is None
    shown.crop(BODY).save(output / "modal-crop.png")
    subprocess.run(["xdotool", "key", "Return"], check=True, timeout=5)
    await_frame("modal-after-return", lambda f: ink(f) < 10)
    logfile = (output / "scummvm.log").read_text(errors="replace").splitlines()
    markers = tuple(line.split("DEBUG: ", 1)[-1] for line in logfile if "DEBUG: " + MARKER in line)
    assert markers == (MARKER,), markers
    return {"readable_ink": ink(shown), "logs": list(markers), "dismissal_waited_for_return": True}


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    evidence = []
    for label, alter in (("normal", False), ("opposite-defaults", True)):
        game, archive = assemble(upstream, output, alter)
        path = output / (label + "-native")
        proof = play_station(game, path, game / "project.json", engine_debug=True,
                             service_check_only=True, service_observer=witness)
        assert proof["service_check_passed"]
        evidence.append({**proof["service_observation"], "archive_sha256": sha256(archive.read_bytes()).hexdigest()})
    assert evidence[0]["archive_sha256"] != evidence[1]["archive_sha256"]
    assert evidence[0]["logs"] == evidence[1]["logs"]
    with Image.open(output / "normal-native/modal-crop.png") as original:
        with Image.open(output / "opposite-defaults-native/modal-crop.png") as altered:
            assert ImageChops.difference(original, altered).getbbox() is None
    (output / "text-channel-applicability.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "identical_modal_pixels": True,
        "identical_debug_line": True, "evidence": evidence,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
