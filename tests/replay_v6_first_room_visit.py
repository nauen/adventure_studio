"""Replay only the verified browser package in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_save_load_probe import open_native_global_menu, verify_global_menu_ready
from adventure_studio.scumm_station_probe import ROOM_COLORS, _click, _walk_click, close_rgb, run
from check_v6_first_room_visit_studio import LINKED, NOTICE
from check_v6_named_native_inspection import extract
from native_text_ink import glyph_ink

# The service scenery animates further right and down during arrival.
# The actual authored default caption is confined to this top-left strip.
WELCOME_TEXT = (192, 184, 384, 213)


def probe(game, output):
    output.mkdir(parents=True, exist_ok=True)
    live, before, after = (output / name for name in ("live-save", "before-first", "after-first"))
    for dest in (live, before, after):
        dest.mkdir(exist_ok=True)
    slot = "tentacle.s01"
    display = os.environ["DISPLAY"]

    def frame():
        return ImageGrab.grab(xdisplay=display).convert("RGB")

    def in_room(image, room):
        return close_rgb(image.getpixel((208, 224)), ROOM_COLORS[room], 8)

    def room(process, expected):
        for _ in range(160):
            assert process.poll() is None
            image = frame()
            if in_room(image, expected):
                return image
            time.sleep(.075)
        raise AssertionError(f"Room {expected} not reached")

    def save(process, dest, tag):
        room(process, "control")
        open_native_global_menu()
        time.sleep(2)
        shot = output / f"{tag}-menu.png"
        frame().save(shot)
        verify_global_menu_ready(shot)
        _click(512, 367)
        time.sleep(2)
        _click(298, 285)
        time.sleep(1)
        subprocess.run(["xdotool", "type", "--clearmodifiers", tag], check=True, timeout=10)
        _click(618, 414)
        for _ in range(80):
            if (live / slot).is_file() and (live / slot).stat().st_size:
                break
            time.sleep(.1)
        else:
            raise AssertionError(f"Stock menu did not create {tag} save")
        room(process, "control")
        shutil.copyfile(live / slot, dest / slot)
        (live / slot).unlink()  # only this disposable test slot
        return sha256((dest / slot).read_bytes()).hexdigest()

    def control(process):
        _walk_click(240, 400)
        room(process, "control")
        time.sleep(.3)

    def enter(process, tag, reference=None):
        room(process, "control")
        _walk_click(768, 400)
        samples = [room(process, "service")]
        end = time.monotonic() + 6
        while time.monotonic() < end:
            assert process.poll() is None
            image = frame()
            if in_room(image, "service"):
                samples.append(image)
            time.sleep(.065)
        idle = samples[-1] if reference is None else reference
        pixels, text = max(((glyph_ink(idle, image, WELCOME_TEXT)["pixels"], image)
                            for image in samples), key=lambda pair: pair[0])
        idle.save(output / f"{tag}-idle.png")
        text.save(output / f"{tag}-peak.png")
        return pixels, idle

    def play(label, save_path, loading, action):
        args = ["scummvm", f"--path={game.resolve()}", f"--savepath={save_path.resolve()}",
                f"--config={output.resolve() / 'scummvm.ini'}", "--music-driver=null"]
        if loading:
            assert (save_path / slot).is_file()
            args.append("--save-slot=1")
        with (output / f"{label}.log").open("w") as log:
            process = subprocess.Popen([*args, "tentacle"], stdout=log, stderr=subprocess.STDOUT,
                                       env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
            try:
                room(process, "control")
                time.sleep(1.0)
                return action(process)
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=10)

    def normal(process):
        initial_save = save(process, before, "Before visit")
        first, idle = enter(process, "first")
        control(process)
        repeat, _ = enter(process, "repeat", idle)
        control(process)
        post_save = save(process, after, "After visit")
        assert initial_save != post_save
        return first, repeat, idle

    first, repeat, idle = play("new", live, False, normal)
    restore_after, _ = play("load-after", after, True, lambda p: enter(p, "load-after", idle))
    restore_before, _ = play("load-before", before, True, lambda p: enter(p, "load-before", idle))
    assert min(first, restore_before) >= 70 and max(repeat, restore_after) < 30, (
        first, repeat, restore_before, restore_after)
    return dict(first_ink=first, repeat_ink=repeat, loaded_before_ink=restore_before,
                loaded_after_ink=restore_after)


def verify(browser, output):
    output.mkdir(parents=True, exist_ok=True)
    meta = json.loads((browser / "browser-first-room-visit.json").read_text())
    archive = browser / "adventure.zip"
    assert sha256(archive.read_bytes()).hexdigest() == meta["archive_sha256"]
    assert (browser / "desktop.zip").read_bytes() == archive.read_bytes()
    game = extract(archive, output / "game")
    with ZipFile(archive) as linked:
        assert {k: sha256(linked.read(k)).hexdigest() for k in LINKED} == meta["linked_sha256"]
    assert {k: sha256((game / k).read_bytes()).hexdigest() for k in LINKED} == meta["linked_sha256"]
    assert NOTICE.encode() in (game / "tentacle.001").read_bytes().translate(bytes(i ^ 0x69 for i in range(256)))
    witness = probe(game, output / "first-visit")
    ends = run(game, output / "both-endings", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "native-first-room-visit.json").write_text(json.dumps({
        **meta, **witness, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path(sys.argv[2]))
