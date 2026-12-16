"""Select French and German in the exact Lighthouse browser export, then save and reload."""
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageOps
from adventure_studio.scumm_dialogue_probe import (
    _capture, _click, _manual_save_paths, _new_manual_save, run as play_lighthouse,
)
from adventure_studio.scumm_language_runtime_probe import SCREEN_GUI_CLICK_Y, SCREEN_GUI_LABEL_REGION
from adventure_studio.scumm_save_load_probe import open_native_global_menu, verify_global_menu_ready
from replay_saved_language_catalog import NOTE, NOTE_REGION
from adventure_studio.scumm_launch import authored_item_center
from adventure_studio.scumm_project import parse_document
from adventure_studio.localization import parse_catalog
from adventure_studio.studio_project import parse_studio_project_with_catalog

NAME = (300, 472, 680, 492)


def run(output):
    proof = json.loads((output / "browser-localization.json").read_text())
    archive = output / "adventure.zip"
    assert proof["passed"] and proof["languages"] == ["de", "en", "fr"]
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    assert (output / "adventure-430.zip").read_bytes() == archive.read_bytes()
    _, _, raw_catalog = parse_studio_project_with_catalog((output / "desktop-final.studio.json").read_text())
    note_text = dict(next(row for row in parse_catalog(raw_catalog).lines
                          if row.id == "room.harbor.object.harbornote.label").translations)
    assert note_text["fr"] == "Carnet du port" and note_text["en"] == note_text["de"] != note_text["fr"]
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
            assert diff(default, old, NAME) < 20  # Fixture copies the old English note name into German.
            assert diff(hud_en, hud_de, SCREEN_GUI_LABEL_REGION) > 20
            for first, second in ((default, added), (old, added)):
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

    native = parse_document((game / "project.json").read_text())
    lantern = next(r for r in native.rooms if r.name == "LanternRoom")
    switch = next(h for h in lantern.hotspots if h.id == "LightSwitch")
    rule_index, use_rule = next((i, row) for i, row in enumerate(lantern.use_rules)
                                if row.item_id == "Harbor::WorkshopKey" and row.target_id == switch.id)
    expected_hint = "The key now opens the northern shed."
    assert use_rule.response == expected_hint
    row = next(row for row in parse_catalog(raw_catalog).lines if row.id == f"room.lanternroom.use.{rule_index}.response")
    assert dict(row.translations) == {"en": expected_hint, "de": "Der Schluessel oeffnet jetzt den Nordschuppen.",
                                      "fr": "La cle ouvre maintenant la remise du nord."}

    def distance(a, b):
        previous = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            current = [i]
            for j, y in enumerate(b, 1):
                current.append(min(previous[j] + 1, current[-1] + 1, previous[j-1] + (x != y)))
            previous = current
        return previous[-1]

    def revised_sentence(ocr):
        # The low-resolution native font can read 'nortyern she'.
        # Require the key and opens phrase exactly, and allow at most
        # two OCR edits only in the final, discriminating object phrase.
        match = re.search(r"\bthe key\b.{0,12}\bopens the ([a-z]+ [a-z]+)\b", ocr)
        return bool(match and distance(match.group(1), "northern shed") <= 2)


    def lantern_witness(folder, process):
        def take(label):
            _capture(folder, label)
            with Image.open(folder / f"scummvm-{label}.png") as frame:
                return frame.crop((192, 184, 832, 455)).convert("RGB")

        def recognize(label, scene, neutral):
            gray = ImageOps.grayscale(scene)
            delta = ImageChops.difference(scene, neutral)
            # Classic room subtitles are not necessarily white. Read both
            # brightness polarities, plus a before/after foreground mask.
            variants = (
                gray.point(lambda p: 0 if p > 150 else 255),
                gray.point(lambda p: 0 if p < 40 else 255),
                ImageOps.grayscale(delta).point(lambda p: 0 if p > 18 else 255),
            )
            found = []
            for index, crop in enumerate(variants):
                path = folder / f"{label}-{index}-ocr.png"
                crop.resize((1280, 542), Image.Resampling.NEAREST).save(path)
                observed = subprocess.run(["tesseract", str(path), "stdout", "--psm", "11"],
                                          capture_output=True, text=True, check=True, timeout=9).stdout
                found.append(" ".join(observed.lower().split()))
            return found

        neutral = take("revised-use-before")
        before = recognize("revised-use-before", neutral, neutral)
        assert not any(revised_sentence(line) for line in before)
        icon = authored_item_center(folder, "revised-use-before", (255, 220, 75), inventory=True)
        for point in ((408, 506), icon, (192 + switch.x * 2 + switch.width, 184 + switch.y * 2 + switch.height)):
            _click(*point)
            time.sleep(.3)
        observations = []
        # Capture quickly before running OCR, so a short subtitle cannot
        # disappear while the previous frame is being interpreted.
        frames = []
        for attempt in range(25):
            name = f"revised-use-after-{attempt:02d}"
            frames.append((name, take(name)))
            if process.poll() is not None:
                break
            time.sleep(.16)
        for name, frame in reversed(frames):
            seen = recognize(name, frame, neutral)
            observations.append(seen)
            for line in seen:
                if revised_sentence(line):
                    return {"updated_hint": line, "expected_exact_hint": expected_hint,
                            "previous_absent": True, "frame": name, "key_icon": icon}
        raise AssertionError(f"Stock ScummVM did not show the revised Use hint: key={icon}, "
                             f"switch={(switch.x, switch.y, switch.width, switch.height)}, OCR={observations!r}")

    report = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                             lantern_observer=lantern_witness,
                             bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    codes = [report.get("uninterrupted_native_ending_exit_code"), report.get("loaded_native_ending_exit_code")]
    assert report["passed"] and codes == [0, 0]
    (output / "expanded-language-native.json").write_text(json.dumps({
        "passed": True, "old_locale": "de", "added_locale": "fr", "slot": saved.name, "ending_exit_codes": codes,
        "archive_sha256": proof["archive_sha256"],
        "updated_use_hint": report["lantern_action_observation"],
        "new_vs_old_name_pixels": diff(old, added, NAME), "restored_name_delta": diff(added, loaded, NAME),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
