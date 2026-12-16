"""Observe removal and reloading before leaving the same room in ScummVM."""
import os
import subprocess
import time

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_station_probe import PANELS, _click, _walk_click, close_rgb
from replay_station_cue_capture import FINISH_TEXT, VERBS
from replay_station_room_prop import CONTROL, DESTINATION, LAMP, ORIGINAL, SERVICE, caption_pixels


def observe_placed_prop_removal(output, process):
    def frame():
        assert process.poll() is None, "ScummVM stopped"
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def lamp(image, region):
        return sum(close_rgb(pixel, LAMP, 9) for pixel in image.crop(region).getdata())

    def act(verb, point=PANELS["status"][2]):
        _click(*VERBS[verb])
        time.sleep(.25)
        subprocess.run(["xdotool", "mousemove", str(point[0]), str(point[1]), "sleep", ".15",
                        "click", "1", "mousemove", "10", "10"], check=True, timeout=5)

    def await_frame(label, condition):
        until = time.monotonic() + 14
        while time.monotonic() < until:
            image = frame()
            if condition(image):
                image.save(output / (label + ".png"))
                return image
            time.sleep(.07)
        image.save(output / (label + "-missing.png"))
        raise AssertionError(f"Native room prop removal not observed: {label}")

    def service(image):
        return close_rgb(image.getpixel((208,224)), SERVICE, 8)

    time.sleep(2)
    assert service(frame()) and lamp(frame(), DESTINATION) < 10
    act("Open")
    await_frame("prop-before-removal", lambda f: service(f) and lamp(f, DESTINATION) > 800)
    act("Pull")
    await_frame("prop-removed-in-same-room", lambda f: service(f) and lamp(f, DESTINATION) < 10)
    # A missing sprite alone could mean an invisible object still occupies
    # the native object slot. Reuse the pre-existing live membership query.
    reference = frame()
    act("Close")

    def change(image, key):
        region = FINISH_TEXT[key]
        return sum(ImageChops.difference(reference.crop(region), image.crop(region))
                   .convert("L").histogram()[20:])

    await_frame("prop-absent-from-native-room-table",
                lambda f: change(f, "seven") >= 100 and change(f, "forty-one") < 70)
    await_frame("absence-notice-cleared", lambda f: max(change(f, key) for key in FINISH_TEXT) < 45)
    act("LookAt", (432,360))
    deadline = time.monotonic() + 2.5
    while time.monotonic() < deadline:
        image = frame()
        assert service(image) and lamp(image, DESTINATION) < 10 and caption_pixels(image) < 20
        time.sleep(.07)
    act("Open")
    await_frame("same-resource-can-be-placed-again", lambda f: service(f) and lamp(f, DESTINATION) > 800)
    _walk_click(240,400)
    await_frame("source-prop-still-visible", lambda f: close_rgb(f.getpixel((208,224)), CONTROL, 8)
                and lamp(f, ORIGINAL) > 800)
    return {"removed_without_room_change": True, "old_click_did_not_execute": True,
            "absent_from_room_table": True,
            "reloaded_in_same_room": True, "source_intact": True}


def run(output):
    import json
    from zipfile import ZipFile

    from adventure_studio.scumm_station_probe import run as play_station
    from queued_game_actions_scenario import LINKED
    from replay_station_v6_queued_game_actions import digest

    meta = json.loads((output / "browser-removed-room-prop.json").read_text())
    archive, saved, desktop = (output / n for n in ("adventure.zip", "removed-prop.studio.json", "desktop.zip"))
    assert meta["passed"] and meta["reopen_width"] == 430
    assert digest(archive) == digest(desktop) == meta["archive_sha256"] and digest(saved) == meta["saved_sha256"]
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in (*LINKED, "story.json", "game-goal.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: digest(game / name) for name in LINKED} == meta["linked_sha256"]
    detail = play_station(game, output / "remove-placed-prop", game / "project.json",
                          service_check_only=True, service_observer=observe_placed_prop_removal)
    assert detail["service_check_passed"]
    end = play_station(game, output / "both-endings", game / "project.json")
    assert end["passed"] and end["native_both_endings_same_visible_consequence"] and end["native_checkpoint_unchanged"]
    (output / "native-removed-room-prop.json").write_text(json.dumps({
        **meta, **detail["service_observation"], "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    from pathlib import Path
    import sys

    run(Path(sys.argv[1]))
