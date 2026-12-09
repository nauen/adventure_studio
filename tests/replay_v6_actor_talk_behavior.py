"""Witness an authored speech reaction and the unmodified stock speaking poses."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as play_professor
from professor_mouth_evidence import measure_professor_mouth

DOOR = (768, 400)
PUSH, PULL = (414, 534), (399, 552)
EMPTY_NOTICE = (258, 220, 520, 262)
RECORDED_NOTICE = (258, 307, 540, 345)


def office(output, process, _pcm):
    def frame():
        if process.poll() is not None:
            raise RuntimeError("ScummVM exited during the figure behavior check.")
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def verb(control):
        _click(*control)
        time.sleep(.25)
        _click(*DOOR)
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)

    def wait(label, predicate, timeout=13):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            image = frame()
            if predicate(image):
                image.save(output / f"speech-behavior-{label}.png")
                return image
            time.sleep(.075)
        frame().save(output / f"speech-behavior-{label}-missing.png")
        raise AssertionError(f"Native figure behavior did not show {label}.")

    def changed(first, last, box):
        return sum(ImageChops.difference(first.crop(box), last.crop(box)).convert("L").histogram()[20:])

    def mouth(image, phase):
        sample = measure_professor_mouth(image)
        return sample is not None and sample.phase == phase

    initial = wait("rest", lambda i: mouth(i, "closed"))
    verb(PUSH)
    before = wait("not-recorded", lambda i: changed(initial, i, EMPTY_NOTICE) >= 70
                  and changed(initial, i, RECORDED_NOTICE) < 70)
    wait("not-recorded-cleared", lambda i: changed(initial, i, EMPTY_NOTICE) < 20)
    verb(PULL)
    opened = wait("talk-open", lambda i: mouth(i, "open"))
    closed = wait("talk-closed", lambda i: mouth(i, "closed"))
    time.sleep(.8)
    verb(PUSH)
    after = wait("recorded", lambda i: changed(initial, i, RECORDED_NOTICE) >= 70
                 and changed(initial, i, EMPTY_NOTICE) < 70)
    wait("recorded-cleared", lambda i: changed(initial, i, RECORDED_NOTICE) < 20)
    return {"before": changed(initial, before, EMPTY_NOTICE),
            "after": changed(initial, after, RECORDED_NOTICE),
            "talk_open_pixels": measure_professor_mouth(opened).open_pixels,
            "talk_closed_pixels": measure_professor_mouth(closed).closed_pixels}


def run(evidence):
    browser = json.loads((evidence / "browser-talk-report.json").read_text())
    archive, saved = evidence / "adventure.zip", evidence / "speech.studio.json"
    assert browser["passed"] and browser["cleared"] and browser["reopen_width"] == 430
    assert sha256(archive.read_bytes()).hexdigest() == browser["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    games = evidence / "game"
    games.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as linked:
        for name in (*names, "project.json", "story.json", "game-goal.json"):
            (games / name).write_bytes(linked.read(name))
    hashes = {name: sha256((games / name).read_bytes()).hexdigest() for name in names}
    assert hashes == browser["linked_sha256"]
    played = play_professor(games, evidence / "gameplay",
                            professor=True, professor_notebook=True, professor_added_route=True,
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                            professor_office_observer=office)
    endings = [played.get("uninterrupted_ending_exit_code"), played.get("loaded_ending_exit_code")]
    assert played["passed"] and endings == [0, 0]
    assert hashes == {name: sha256((games / name).read_bytes()).hexdigest() for name in names}
    (evidence / "native-talk-report.json").write_text(json.dumps({
        "passed": True, "ending_exit_codes": endings, "linked_sha256": hashes,
        **played["office_native_voice"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
