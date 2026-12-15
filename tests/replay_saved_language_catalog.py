"""Play the exact browser-linked Lighthouse ZIP and restore its selected language."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageChops

from adventure_studio.scumm_dialogue_probe import _capture, _click, _manual_save_paths, _new_manual_save
from adventure_studio.scumm_language_runtime_probe import SCREEN_GUI_CLICK_Y, SCREEN_GUI_LABEL_REGION
from adventure_studio.scumm_save_load_probe import (
    open_native_global_menu, verify_global_menu_ready, verify_loaded_language_selection,
)
from replay_station_music_loop import RATE, capture, first_tone

NOTE = (225, 80, 180)
# The HarborNote graphic occupies this authored block in the native 2x viewport.
NOTE_REGION = (432, 384, 464, 416)
CAPTION_REGION = (270, 230, 625, 305)
PITCH = {"en": 440, "de": 660}


def visible_language_labels(path):
    """Both authored test labels must paint actual pixels in the verb HUD."""
    _, top, _, bottom = SCREEN_GUI_LABEL_REGION
    with Image.open(path) as frame:
        rgb = frame.convert("RGB")
        background = rgb.getpixel((198, top + 2))
        return [
            sum(max(abs(a - b) for a, b in zip(pixel, background)) > 20
                for pixel in rgb.crop((left, top, left + 31, bottom)).getdata())
            for left in (210, 262)
        ]


def run(output, require_visible_selector=False, paged=False, force_subtitles=False):
    proof = json.loads((output / "browser-localization.json").read_text())
    assert proof["passed"]
    pitch = {**PITCH, "fi": 550, "tr": 770} if paged else PITCH
    if paged:
        assert proof["languages"] == ["cs", "da", "de", "en", "es", "fi", "fr", "hu", "it", "nl", "no", "pl", "pt", "ro", "sk", "sv", "tr"]
        assert sha256((output / "adventure.zip").read_bytes()).hexdigest() == proof["archive_sha256"]
    assert sha256((output / "lighthouse-with-language.studio.json").read_bytes()).hexdigest() == proof["saved_sha256"]
    game, saves, frames = (output / name for name in ("game", "saves", "frames"))
    for directory in (game, saves, frames):
        directory.mkdir(exist_ok=True)
    with ZipFile(output / "adventure.zip") as z:
        for name in ("tentacle.000", "tentacle.001"):
            data = z.read(name)
            assert sha256(data).hexdigest() == proof["linked_sha256"][name]
            (game / name).write_bytes(data)
        if "tentacle.sou" in z.namelist():
            (game / "tentacle.sou").write_bytes(z.read("tentacle.sou"))

    raw = output / "voice-first.raw"
    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
            f"--config={(output / 'native.ini').resolve()}", f"--output-rate={RATE}", "--sfx-volume=255"]
    if force_subtitles:
        args += ["--subtitles", "--speech-volume=255"]
    if paged:
        args.append("--music-driver=fluidsynth")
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
        nonlocal proc, raw
        raw = output / ("voice-first.raw" if slot is None else "voice-restored.raw")
        raw.unlink(missing_ok=True)
        suffix = [] if slot is None else [f"--save-slot={slot}"]
        proc = subprocess.Popen([*args, *suffix, "tentacle"], stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "SDL_AUDIODRIVER": "disk",
                                     "SDL_DISKAUDIOFILE": str(raw.resolve())})

    def wait(check, purpose, seconds=18):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and proc.poll() is None:
            got = check()
            if got:
                return got
            time.sleep(.15)
        raise RuntimeError(f"No native evidence for {purpose}; exit={proc.poll()}")

    def snapshot(name):
        _capture(frames, name)
        return frames / (f"scummvm-{name}.png")

    def wait_language_labels(name):
        def read_labels():
            frame = snapshot(name)
            return frame if min(visible_language_labels(frame)) >= 24 else None
        return wait(read_labels, f"both language labels: {name}")

    def note(name):
        def draw():
            with Image.open(snapshot(name)) as frame:
                border = frame.convert("RGB").crop(NOTE_REGION)
                count = sum(all(abs(a - b) <= 8 for a, b in zip(pixel, NOTE))
                            for pixel in border.getdata())
            if count >= 64:
                x, y, right, bottom = NOTE_REGION
                return (x + right) // 2, (y + bottom) // 2

        return wait(draw, "visible Harbor note in its authored block")

    def key(*args):
        subprocess.run(["xdotool", *args], check=True, timeout=10)

    def speak(language, label):
        x, y = note(label + "-room")
        _click(234, 563)  # Existing Close verb.
        key("mousemove", str(x), str(y))
        time.sleep(.25)
        command_label = snapshot(label + "-object-name")
        before = raw.stat().st_size / (RATE * 4)
        _click(x, y)

        def listen():
            if raw.stat().st_size / (RATE * 4) < before + .35:
                return None
            return first_tone(capture(raw), pitch[language], before)
        heard = wait(listen, "the chosen language's audible reply")
        for alternate in pitch.keys() - {language}:
            assert first_tone(capture(raw), pitch[alternate], before, heard + .15) is None
        def caption():
            frame = snapshot(label + "-subtitle")
            return frame if changes(command_label, frame, CAPTION_REGION) > 25 else None

        screenshot = wait(caption, "the chosen language's visible caption")

        def finished():
            frame = snapshot(label + "-finished")
            return changes(command_label, frame, CAPTION_REGION) < 20

        wait(finished, "the spoken line to finish naturally")
        return command_label, screenshot, heard - before

    def changes(a, b, region):
        with Image.open(a) as old, Image.open(b) as new:
            diff = ImageChops.difference(old.convert("RGB").crop(region), new.convert("RGB").crop(region))
            return sum(max(pixel) >= 24 for pixel in diff.getdata())

    try:
        with (output / "scummvm.log").open("w") as log:
            start(log)
            note("boot")
            if require_visible_selector and not paged:
                initial = wait_language_labels("language-initial")
            en_name, en_caption, en_latency = speak("en", "en")
            key("mousemove", "10", "10")
            time.sleep(.25)
            default = snapshot("language-en")
            def click_language(x):
                # ScummVM samples the pointer before the native mouse event.
                key("mousemove", str(x), str(SCREEN_GUI_CLICK_Y), "sleep", ".2", "click", "1")
                key("mousemove", "10", "10")
                time.sleep(.35)

            if paged:
                click_language(423)
                page_two = snapshot("language-page-two")
                assert changes(default, page_two, SCREEN_GUI_LABEL_REGION) > 40
                click_language(267)  # Finnish, second slot on page two.
                fi_name, fi_caption, fi_latency = speak("fi", "fi")
                assert changes(en_name, fi_name, (300, 472, 680, 492)) > 25
                assert changes(en_caption, fi_caption, CAPTION_REGION) > 25
                for _ in range(3):  # Page two to page five.
                    click_language(423)
                click_language(215)  # Turkish, first and only slot on page five.
                chosen = "tr"
            else:
                click_language(215)
                chosen = "de"
            selected = snapshot(f"language-{chosen}")
            chosen_name, chosen_caption, chosen_latency = speak(chosen, chosen)
            if paged:
                click_language(319)  # Empty third slot on the last page.
                assert changes(selected, snapshot("after-empty-language-slot"), SCREEN_GUI_LABEL_REGION) < 20
                empty_name, empty_caption, _ = speak(chosen, "empty-slot-retains-language")
                assert changes(chosen_name, empty_name, (300, 472, 680, 492)) < 20
                assert changes(en_caption, empty_caption, CAPTION_REGION) > 25
                assert changes(fi_caption, chosen_caption, CAPTION_REGION) > 25

            names = (300, 472, 680, 492)
            captions = (192, 184, 832, 440)
            assert changes(en_name, chosen_name, names) > 25
            assert changes(en_caption, chosen_caption, captions) > 25

            slots = _manual_save_paths(saves)
            time.sleep(2)
            open_native_global_menu()
            time.sleep(1.5)
            verify_global_menu_ready(snapshot("save-menu"))
            _click(512, 367)
            time.sleep(1.5)
            _click(298, 285)
            time.sleep(1.5)
            key("type", f"Lighthouse {chosen.upper()}")
            _click(618, 414)
            saved = wait(lambda: _new_manual_save(saves, slots), "a new native save slot")
            stop()
            start(log, int(saved.suffix[2:]))
            note("loaded-room")
            time.sleep(.4)
            key("mousemove", "10", "10")
            loaded = snapshot("language-restored")
            loaded_name, loaded_caption, loaded_latency = speak(chosen, "loaded")
            assert changes(chosen_name, loaded_name, names) < 20
            assert changes(en_caption, loaded_caption, CAPTION_REGION) > 25
            (output / "restored-speech.json").write_text(json.dumps({
                "slot": saved.name, "restored_reply_seconds": loaded_latency,
                "linked_sha256": proof["linked_sha256"],
            }, indent=2) + "\n")
            key("mousemove", "10", "10")
            time.sleep(.25)
            snapshot("language-restored-after-action")
            try:
                if require_visible_selector and not paged:
                    initial_counts = visible_language_labels(initial)
                    labels = {name: visible_language_labels(frame) for name, frame in (
                        ("default", default), ("selected", selected), ("restored", loaded),
                        ("English object label", en_name), ("German object label", chosen_name),
                        ("restored object label", loaded_name),
                    )}
                    if any(any(abs(now - want) > 4 for now, want in zip(counts, initial_counts))
                           for counts in labels.values()):
                        raise ValueError(f"A regular verb clipped a language label: startup {initial_counts}; {labels}")
                persistence = verify_loaded_language_selection(default, selected, loaded)
                selector = {"verified": True, **persistence}
            except ValueError as error:
                # The stock engine played the saved language above. Keep the
                # separate, pre-existing selector rendering defect observable.
                selector = {"verified": False, "reason": str(error)}
                if require_visible_selector:
                    raise
    finally:
        stop()

    (output / "native-localization.json").write_text(json.dumps({
        "passed": True, "linked_sha256": proof["linked_sha256"], "slot": saved.name,
        "en_reply_seconds": en_latency, f"{chosen}_reply_seconds": chosen_latency,
        **({"fi_reply_seconds": fi_latency, "empty_slot_retained_language": True} if paged else {}),
        "restored_reply_seconds": loaded_latency,
        "restored_language_via_subtitle_label_and_audio": True,
        "visible_language_selector": selector,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), require_visible_selector="--strict-language-selector" in sys.argv[2:],
        paged="--paged-language-selector" in sys.argv[2:])
