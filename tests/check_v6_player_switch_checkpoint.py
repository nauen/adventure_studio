"""Loading resumes the saved playable figure, position and separate inventory."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

from adventure_studio.studio_sequences import append_sequence_step
from check_v6_player_switch import browser, seed
from test_native_scripted_checkpoint import LOAD, SAVE

SLOT = 9


def checkpoint_fixture():
    story, raw = seed()
    for room, target, verb, action in (
        ("Airlock", "WindowPanel", "Open", SAVE),
        ("Service", "StatusPanel", "Pull", LOAD),
    ):
        raw = append_sequence_step(raw, room, target, verb, action, None, None, None, SLOT)
    return story, raw


def stock(output):
    from adventure_studio.scumm_dialogue_probe import _click, _run, _walk_click, color_mask
    from adventure_studio.scumm_launch import INVENTORY_REGION, close_rgb
    from adventure_studio.scumm_station_probe import (
        ITEMS, PANELS, PILOT_RGB, ROOM_COLORS, WINDOW_CLICK, _measure, run as station,
    )
    from check_v6_named_native_inspection import extract
    from probe_station_actor_presence_two_rooms import await_measure
    from replay_station_cue_capture import VERBS

    def witness(folder, process):
        saves = Path(next(arg.split("=", 1)[1] for arg in process.args if arg.startswith("--savepath=")))
        checkpoint = saves / f"tentacle.c{SLOT:02d}"
        assert not checkpoint.exists()

        def activate(verb, center):
            _click(*VERBS[verb])
            time.sleep(.2)
            _click(*center)
            _run(["xdotool", "mousemove", "10", "10"], timeout=5)

        def state(room, has_relay, pilot=None, *, slot_required=False):
            def observe(image):
                relay = _measure(image, INVENTORY_REGION, ITEMS["relay"][0])[0]
                # The actual click moves the pilot up to the window before save;
                # a bottom-lane crop misses her even though the slot exists.
                scene = (192, 184, 832, 472)
                actor_px, x = _measure(image, scene, PILOT_RGB)
                bbox = color_mask(image, scene, PILOT_RGB, 18).getbbox()
                y = (bbox[1] + bbox[3] - 1) / 4 if bbox else None
                same_room = close_rgb(image.getpixel((208, 224)), ROOM_COLORS[room], 8)
                return (same_room and (relay >= 150 if has_relay else relay < 10)
                        and (pilot is None or (actor_px >= 250 and x is not None and y is not None and pilot(x, y)))
                        and (not slot_required or checkpoint.is_file() and checkpoint.stat().st_size > 0),
                        {"room": room, "relay_pixels": relay, "pilot_pixels": actor_px, "pilot_x": x, "pilot_y": y})
            return observe

        activate("Open", PANELS["status"][2])
        hero = await_measure(folder, process, "hero-has-relay", state("service", True))
        activate("Close", PANELS["status"][2])
        arrived = await_measure(folder, process, "pilot-in-airlock", state("airlock", False, lambda x, y: 91 < x < 118))
        activate("Open", WINDOW_CLICK)
        saved = await_measure(folder, process, "pilot-saved", state("airlock", False, lambda x, y: x < 145, slot_required=True))
        saved_hash = sha256(checkpoint.read_bytes()).hexdigest()
        _walk_click(536, 450)
        moved = await_measure(folder, process, "pilot-moved-after-save",
                              state("airlock", False, lambda x, y: x > max(148, saved["pilot_x"] + 20)))
        activate("Close", WINDOW_CLICK)
        hero_before_load = await_measure(folder, process, "hero-before-load", state("service", True))
        activate("Pull", PANELS["status"][2])
        loaded = await_measure(folder, process, "pilot-loaded-at-saved-position",
                               state("airlock", False, lambda x, y: abs(x - saved["pilot_x"]) <= 8 and abs(y - saved["pilot_y"]) <= 8))
        _walk_click(536, 450)
        controlled = await_measure(folder, process, "pilot-still-controlled-after-load",
                                   state("airlock", False, lambda x, y: x > max(148, loaded["pilot_x"] + 20)))
        activate("Close", WINDOW_CLICK)
        hero_after_load = await_measure(folder, process, "hero-keeps-own-inventory", state("service", True))
        assert sha256(checkpoint.read_bytes()).hexdigest() == saved_hash
        return {"hero": hero, "pilot_arrival": arrived, "pilot_saved": saved, "pilot_moved": moved,
                "hero_before_load": hero_before_load, "pilot_loaded": loaded, "pilot_controlled": controlled,
                "hero_after_load": hero_after_load, "save_sha256": saved_hash}

    archive = output / "game-430.zip"
    assert archive.read_bytes() == (output / "game-1440.zip").read_bytes()
    game = extract(archive, output / "linked")
    observed = station(game, output / "observed", game / "project.json", service_observer=witness,
                       service_check_only=True)
    reference = station(game, output / "reference", game / "project.json")
    assert observed["service_check_passed"]
    assert reference["passed"] and reference["native_both_endings_same_visible_consequence"]
    assert reference["native_checkpoint_unchanged"]
    (output / "player-switch-checkpoint.json").write_text(json.dumps({
        **observed["service_observation"], "both_endings_passed": True,
        "reference_checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest()
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[2])
    output.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "browser":
        browser(output, checkpoint_fixture, verify_mobile_save=True)
    else:
        stock(output)
