"""Select French and German in the exact Lighthouse browser export, then save and reload."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageChops
from adventure_studio.scumm_dialogue_probe import (
    _capture, _click, _manual_save_paths, _new_manual_save, run as play_lighthouse,
)
from adventure_studio.scumm_language_runtime_probe import SCREEN_GUI_CLICK_Y, SCREEN_GUI_LABEL_REGION
from adventure_studio.scumm_save_load_probe import open_native_global_menu, verify_global_menu_ready
from replay_saved_language_catalog import NOTE, NOTE_REGION

NAME = (300, 472, 680, 492)


def run(output):
    proof = json.loads((output / "browser-localization.json").read_text())
    archive = output / "adventure.zip"
    assert proof["passed"] and proof["languages"] == ["de", "en", "fr"]
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    assert (output / "adventure-430.zip").read_bytes() == archive.read_bytes()
    game, saves, frames = (output / name for name in ("game", "saves", "frames"))
    for directory in (game, saves, frames):
        directory.mkdir(exist_ok=True)
    with ZipFile(archive) as bundle:
        for name in ("tentacle.000", "tentacle.001", "tentacle.sou", "game-goal.json", "project.json", "story.json"):
            if name in bundle.namelist():
                data = bundle.read(name)
                if name in proof["linked_sha256"]:
                    assert sha256(data).hexdigest() == proof["linked_sha256"][name]
                (game / name).write_bytes(data)

    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
            f"--config={(output / 'native.ini').resolve()}", "--music-driver=fluidsynth", "--subtitles"]
    proc = None

    def stop():
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)

    def start(log, slot=None):
        nonlocal proc
        suffix = [] if slot is None else [f"--save-slot={slot}"]
        proc = subprocess.Popen([*args, *suffix, "tentacle"], stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "SDL_AUDIODRIVER": "dummy"})

    def wait(check, purpose, seconds=18):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and proc.poll() is None:
            value = check()
            if value:
                return value
            time.sleep(.15)
        raise AssertionError(f"No native evidence for {purpose}; exit={proc.poll()}")

    def snapshot(name):
        _capture(frames, name)
        return frames / (f"scummvm-{name}.png")

    def note(name):
        def draw():
            with Image.open(snapshot(name)) as frame:
                border = frame.convert("RGB").crop(NOTE_REGION)
                count = sum(all(abs(a - b) <= 8 for a, b in zip(pixel, NOTE))
                            for pixel in border.getdata())
            if count >= 64:
                x, y, right, bottom = NOTE_REGION
                return (x + right) // 2, (y + bottom) // 2
        return wait(draw, "visible Lighthouse note")

    def keys(*args):
        subprocess.run(["xdotool", *args], check=True, timeout=10)

    def label(name):
        x, y = note(name + "-room")
        _click(234, 563)  # Existing Close verb, selecting only the cursor label.
        keys("mousemove", str(x), str(y), "sleep", ".35")
        return snapshot(name + "-object")

    def neutral(name):
        keys("mousemove", "10", "10", "sleep", ".35")
        return snapshot(name)

    def select(x):
        keys("mousemove", str(x), str(SCREEN_GUI_CLICK_Y), "sleep", ".2", "click", "1")
        keys("mousemove", "10", "10", "sleep", ".35")

    def diff(a, b, region):
        with Image.open(a) as before, Image.open(b) as after:
            pixels = ImageChops.difference(before.convert("RGB").crop(region),
                                          after.convert("RGB").crop(region))
            return sum(max(pixel) >= 24 for pixel in pixels.getdata())

    try:
        with (output / "scummvm.log").open("w") as log:
            start(log)
            default = label("initial-en")
            hud_en = neutral("language-en")
            select(215)  # German, first slot.
            old = label("de")
            hud_de = neutral("language-de")
            select(319)  # French, third slot, added by the Studio.
            added = label("fr")
            hud_fr = neutral("language-fr")
            for first, second in ((default, old), (default, added), (old, added)):
                assert diff(first, second, NAME) > 25
            assert diff(hud_en, hud_fr, SCREEN_GUI_LABEL_REGION) > 20
            assert diff(hud_de, hud_fr, SCREEN_GUI_LABEL_REGION) > 20
            slots = _manual_save_paths(saves)
            time.sleep(2)
            open_native_global_menu()
            time.sleep(1.5)
            verify_global_menu_ready(snapshot("save-menu"))
            _click(512, 367)
            time.sleep(1.5)
            _click(298, 285)
            time.sleep(1.5)
            keys("type", "Lighthouse FR")
            _click(618, 414)
            saved = wait(lambda: _new_manual_save(saves, slots), "a new native save slot")
            stop()
            start(log, int(saved.suffix[2:]))
            loaded = label("fr-reloaded")
            hud_loaded = neutral("language-restored")
            assert diff(added, loaded, NAME) < 20
            assert diff(old, loaded, NAME) > 25
            assert diff(hud_fr, hud_loaded, SCREEN_GUI_LABEL_REGION) < 20
    finally:
        stop()

    report = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                             bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    codes = [report.get("uninterrupted_native_ending_exit_code"), report.get("loaded_native_ending_exit_code")]
    assert report["passed"] and codes == [0, 0]
    (output / "expanded-language-native.json").write_text(json.dumps({
        "passed": True, "old_locale": "de", "added_locale": "fr", "slot": saved.name, "ending_exit_codes": codes,
        "archive_sha256": proof["archive_sha256"],
        "new_vs_old_name_pixels": diff(old, added, NAME), "restored_name_delta": diff(added, loaded, NAME),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
