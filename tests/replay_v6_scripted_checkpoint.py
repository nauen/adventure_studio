"""Verify game-controlled and normal saves of distinct states in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, run as lighthouse
from adventure_studio.scumm_launch import colored_item_pixels, door_center
from adventure_studio.scumm_save_load_probe import (
    open_native_global_menu, verify_global_menu_ready, verify_no_original_menu_behind_gmm,
)

KEY, NOTE = (255, 220, 75), (225, 80, 180)
NPC, SCENE = (195, 40, 45), (192, 184, 832, 472)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def capture(output, name):
    frame = output / f"scummvm-{name}.png"
    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").save(frame)
    return frame


def inventory(output, frame, picked):
    key = colored_item_pixels(output, frame, KEY, inventory=True)
    note = colored_item_pixels(output, frame, NOTE, inventory=True)
    ground = colored_item_pixels(output, frame, NOTE)
    return key >= 40 and (note >= 40 and ground < 10 if picked else note < 10 and ground >= 40)


def wait(output, process, label, predicate, timeout=24):
    until = time.monotonic() + timeout
    while process.poll() is None and time.monotonic() < until:
        capture(output, label)
        if predicate(label):
            return
        time.sleep(.15)
    raise AssertionError(f"Native game did not reach checkpoint state {label}")


def observer(output, process, note):
    savepath = Path(next(arg.split("=", 1)[1] for arg in process.args if arg.startswith("--savepath=")))
    temporary = savepath / "tentacle.c01"
    manual = savepath / "tentacle.s01"
    assert not temporary.exists() and not manual.exists()
    target = door_center(output, "reward-repeated")

    def verb(y):
        _click(414, y)
        time.sleep(.25)
        _click(*target)
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    wait(output, process, "cut-before", lambda f: inventory(output, f, False))
    verb(534)  # authored Push saves the checkpoint while the note is on the floor
    wait(output, process, "cut-saved", lambda f: temporary.is_file() and inventory(output, f, False))
    _click(328, 506)
    time.sleep(.25)
    _click(*note)
    wait(output, process, "cut-picked", lambda f: inventory(output, f, True))
    time.sleep(2)

    # Real in-game ScummVM save menu. Its first slot intentionally has a
    # different state even though it has the same number as the checkpoint.
    open_native_global_menu()
    time.sleep(2)
    menu = capture(output, "cut-manual-menu")
    verify_global_menu_ready(menu)
    verify_no_original_menu_behind_gmm(menu)
    _click(512, 367)
    time.sleep(2)
    _click(298, 285)
    time.sleep(2)
    subprocess.run(["xdotool", "type", "--clearmodifiers", "--delay", "60", "Note already collected"], check=True, timeout=12)
    _click(618, 414)
    wait(output, process, "cut-manual-saved", lambda f: manual.is_file() and inventory(output, f, True))
    manual_sha, temp_sha = digest(manual), digest(temporary)
    assert manual_sha != temp_sha

    verb(562)  # authored Pull reloads the distinct checkpoint
    wait(output, process, "cut-restored", lambda f: inventory(output, f, False))
    assert digest(manual) == manual_sha and digest(temporary) == temp_sha
    return {"manual_slot_name": manual.name, "checkpoint_slot_name": temporary.name,
            "manual_sha256": manual_sha, "checkpoint_sha256": temp_sha,
            "save_directory": savepath.name, "checkpoint_restored_note_to_floor": True}


def run(evidence):
    browser = json.loads((evidence / "browser-checkpoint-report.json").read_text())
    archive, saved = evidence / "adventure.zip", evidence / "checkpoint.studio.json"
    assert browser["passed"] and browser["reopen_width"] == 430
    assert digest(archive) == browser["archive_sha256"] and digest(saved) == browser["saved_sha256"]
    game, gameplay = evidence / "game", evidence / "gameplay"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(archive) as linked:
        for name in (*names, "project.json", "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    hashes = {name: digest(game / name) for name in names}
    assert hashes == browser["linked_sha256"]
    played = lighthouse(game, gameplay, reward_rgb=KEY, bound_actor_rgb=NPC,
                        bound_actor_region=SCENE, lighthouse_before_note_observer=observer)
    endings = [played["uninterrupted_native_ending_exit_code"], played["loaded_native_ending_exit_code"]]
    assert played["passed"] and endings == [0, 0]
    witness = played["harbor_note_observation"]
    saves = gameplay / witness.pop("save_directory")
    manual = saves / witness["manual_slot_name"]
    assert digest(manual) == witness["manual_sha256"]
    with (gameplay / "manual-slot-reload.log").open("w") as log:
        process = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
             f"--config={saves.resolve() / 'scummvm.ini'}", "--save-slot=1", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait(gameplay, process, "cut-manual-reloaded", lambda f: inventory(gameplay, f, True))
        finally:
            process.terminate()
            process.wait(timeout=10)
    assert digest(manual) == witness["manual_sha256"]
    assert hashes == {name: digest(game / name) for name in names}
    (evidence / "native-checkpoint-report.json").write_text(json.dumps({
        "passed": True, "manual_slot_reloaded_note": True, "linked_sha256": hashes,
        "ending_exit_codes": endings, **witness,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
