"""Verify stock save/reload on the identical large desktop/mobile inventory build."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_save_load_probe import open_native_global_menu, verify_global_menu_ready, verify_save_menu_open
from adventure_studio.scumm_station_probe import _click, close_rgb, run as play_station
from probe_v6_linker_inventory_capacity import witness


def verify(authored, output):
    output.mkdir(parents=True, exist_ok=True)
    metadata = json.loads((authored / "browser-inventory-capacity.json").read_text())
    archive = authored / "adventure.zip"
    assert metadata["passed"] and metadata["desktop_mobile_byte_identical"] and metadata["max_inventory"] == 24
    assert sha256(archive.read_bytes()).hexdigest() == metadata["archive_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("project.json", "story.json", "game-goal.json", "tentacle.000", "tentacle.001"):
            (game / name).write_bytes(linked.read(name))

    def saved_paging(folder, proc):
        assert witness(folder, proc, sample=(616, 520), prior_after_pickup=(245,100,60))["at_least_21_held"]
        proc_options = list(proc.args)
        save_dir = Path(next(x.partition("=")[2] for x in proc_options if x.startswith("--savepath=")))

        def frame(process):
            assert process.poll() is None
            return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

        def wait_frame(process, label, check):
            for _ in range(60):
                image = frame(process)
                if check(image):
                    image.save(folder / (label + ".png"))
                    return
                time.sleep(.2)
            frame(process).save(folder / (label + "-failed.png"))
            raise AssertionError(f"Native stage not observed: {label}")

        icon_pixels = tuple((x, y) for y in (520, 560) for x in (552, 632, 712, 792))

        def slots(image):
            return sum(close_rgb(image.getpixel(point), (240,175,95), 12) for point in icon_pixels)

        def pages(process, key):
            wait_frame(process, key+"-page-1", lambda im: slots(im) == 8)
            _click(478, 558)
            time.sleep(.6)
            # Page 2 starts with item nine, whose border differs from item one.
            wait_frame(process, key+"-page-2", lambda im: slots(im) == 8 and
                       close_rgb(im.getpixel((536,520)), (225,80,180), 12))
            _click(478, 558)
            time.sleep(.6)
            wait_frame(process, key+"-page-3", lambda im: slots(im) == 5)
            for _ in range(2):
                _click(478, 514)
                time.sleep(.6)
            wait_frame(process, key+"-returned", lambda im: slots(im) == 8 and
                       close_rgb(im.getpixel((536,520)), (160,230,55), 12))

        pages(proc, "collected")
        open_native_global_menu()
        time.sleep(2)
        frame(proc).save(folder / "inventory-save-menu.png")
        verify_global_menu_ready(folder / "inventory-save-menu.png")
        _click(512, 367)
        time.sleep(2)
        frame(proc).save(folder / "inventory-save-picker.png")
        verify_save_menu_open(folder / "inventory-save-menu.png", folder / "inventory-save-picker.png")
        _click(298, 285)
        time.sleep(2)
        subprocess.run(["xdotool", "type", "--clearmodifiers", "--delay", "60", "Inventory 21"], check=True, timeout=15)
        _click(618, 414)
        slot = save_dir / "tentacle.s01"
        wait_frame(proc, "saved-with-inventory", lambda im: slot.is_file() and slot.stat().st_size > 0 and slots(im) == 8)
        digest = sha256(slot.read_bytes()).hexdigest()
        proc.terminate()
        proc.wait(timeout=10)
        with (folder / "inventory-reload.log").open("w") as log:
            reload = subprocess.Popen([*proc_options[:-1], "--save-slot=1", proc_options[-1]],
                                      stdout=log, stderr=subprocess.STDOUT,
                                      env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
            try:
                wait_frame(reload, "inventory-reloaded", lambda im:
                           close_rgb(im.getpixel((208,224)), (80,105,125), 10) and slots(im) == 8)
                pages(reload, "reloaded")
                assert sha256(slot.read_bytes()).hexdigest() == digest
            finally:
                reload.terminate()
                reload.wait(timeout=10)
        return {"actual_collected_visible_slots": [8,8,5], "reloaded_visible_slots": [8,8,5],
                "saved_checkpoint_unchanged": True, "saved_checkpoint_sha256": digest}

    evidence = play_station(game, output / "proof", game / "project.json", service_check_only=True,
                            service_observer=saved_paging)
    assert evidence["service_check_passed"]
    (output / "native-inventory-checkpoint.json").write_text(json.dumps({
        **metadata, **evidence["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:3]))
