"""Player-visible thought and subsequent normal mouth motion on the browser export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _push_terminal, run as professor
from professor_mouth_evidence import measure_professor_mouth
from replay_v6_actor_talk_behavior import DOOR, PULL

# Left half of the assistant’s overhead text, above her closed mouth.
# The player approaches the door to the right of x=565, outside this witness.
ABOVE_ASSISTANT = (250, 206, 565, 367)


def observer(output, process, _pcm):
    def frame():
        assert process.poll() is None, "ScummVM stopped during the thought check"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def wait(label, predicate):
        end = time.monotonic() + 14
        while time.monotonic() < end:
            img = frame()
            if predicate(img):
                img.save(output / f"thought-{label}.png")
                return img
            time.sleep(.045)
        img.save(output / f"thought-{label}-missing.png")
        raise AssertionError(f"Native actor text did not reach {label}")

    def phase(img, expected):
        mouth = measure_professor_mouth(img)
        return mouth is not None and mouth.phase == expected

    rest = wait("rest", lambda img: phase(img, "closed"))

    def ink(img):
        diff = ImageChops.difference(img.crop(ABOVE_ASSISTANT), rest.crop(ABOVE_ASSISTANT))
        return sum(diff.convert("L").histogram()[18:])

    _push_terminal(*DOOR)
    visible = wait("caption", lambda img: ink(img) > 160)
    assert phase(visible, "closed"), "The thought began with a speaking mouth pose"
    count, end = 0, time.monotonic() + 12
    while time.monotonic() < end:
        img = frame()
        if ink(img) < 70:
            break
        assert phase(img, "closed"), "Mouth animation leaked into a thought frame"
        count += 1
        time.sleep(.045)
    img.save(output / "thought-after-caption.png")
    assert count >= 12 and ink(img) < 70, f"Thought did not stay visible and clear: {count} frames, {ink(img)} pixels"
    _click(*PULL)
    time.sleep(.25)
    _click(*DOOR)
    subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
    talking = wait("normal-speech-open", lambda img: phase(img, "open"))
    wait("normal-speech-closed", lambda img: phase(img, "closed"))
    return {"thought_ink": ink(visible), "closed_mouth_frames_during_thought": count,
            "following_speech_open_pixels": measure_professor_mouth(talking).open_pixels}


def run(evidence):
    browser = json.loads((evidence / "browser-thought-report.json").read_text())
    archive, saved = evidence / "adventure.zip", evidence / "thought.studio.json"
    assert browser["passed"] and browser["reopen_width"] == 430
    assert sha256(archive.read_bytes()).hexdigest() == browser["archive_sha256"]
    assert sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001", "project.json")
    with ZipFile(archive) as linked:
        for name in (*names, "game-goal.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert hashes == browser["linked_sha256"]
    played = professor(game, evidence / "native", professor=True, bound_actor_rgb=(195, 40, 45),
                       bound_actor_region=(192, 184, 832, 472), professor_office_observer=observer)
    endings = [played.get("uninterrupted_ending_exit_code"), played.get("loaded_ending_exit_code")]
    assert played["passed"] and endings == [0, 0]
    assert hashes == {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    (evidence / "native-thought-report.json").write_text(json.dumps({
        "passed": True, "endings": endings, "linked_sha256": hashes, **played["office_native_voice"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
