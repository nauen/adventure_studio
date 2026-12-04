"""Prove actual custody, native Save/Load, return, and both unchanged endings."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageChops, ImageGrab

from adventure_studio.scumm_dialogue_probe import _actor_body_measure, _click, _run, _walk_click
from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from adventure_studio.scumm_launch import close_rgb, open_door_center, scene_pixel
from adventure_studio.scumm_launch import door_state_pixels, inventory_slot_marker_pixels
from lighthouse_inventory_handoff_oracle import observe_inventory_handoffs
from replay_lighthouse_inventory_condition import _ink


def observe(output, stage, capture, save, reload, colors, return_click, bound_actor):
    ingredients, key, note = colors
    wire = ingredients[0]
    controls = (key, note) if stage == "before-pickup" else (key, note, ingredients[1])
    actor_rgb, actor_region = bound_actor

    def actor_target(frame):
        count, location = _actor_body_measure(output, frame, actor_rgb, actor_region)
        return location if count >= 1200 else None

    def in_harbor(frame):
        return (close_rgb(scene_pixel(output, frame), (70, 130, 190))
                and door_state_pixels(output, frame)[1] >= 40 and actor_target(frame) is not None)

    def has_wire(frame, expected):
        slots = inventory_slot_marker_pixels(output, frame, wire)
        return ((sum(p >= 10 for p in slots) == 1 and max(slots) >= 40) if expected
                else not any(p >= 10 for p in slots))

    def use(verb_y, frame, expected):
        x, y = actor_target(frame)
        for _ in range(3):
            _run(["xdotool", "mousemove", "416", str(verb_y), "sleep", "0.12",
                  "mousedown", "1", "sleep", "0.15", "mouseup", "1"])
            time.sleep(.25)
            _run(["xdotool", "mousemove", str(x), str(y)])
            time.sleep(.25)
            shot = ImageGrab.grab()
            shot.save(output / f"scummvm-{frame}-verb.png")
            label = _ink(shot, (390, verb_y - 10, 443, verb_y + 12))
            line = _ink(shot, (192, 472, 832, 497))
            if label.getbbox() is not None and line.getbbox() is not None:
                label = label.crop(label.getbbox())
                left, top, _, _ = line.getbbox()
                if not ImageChops.difference(
                        label, line.crop((left, top, left + label.width, top + label.height))).getbbox():
                    break
        else:
            raise AssertionError(f"{frame}: requested verb was not selected")
        _click(x, y)
        _run(["xdotool", "mousemove", "10", "10"])
        time.sleep(1.0)
        return lambda f: in_harbor(f) and has_wire(f, expected)

    _walk_click(*return_click)
    start = "handoff-arrival-" + stage
    capture(start, lambda f: in_harbor(f) and has_wire(f, stage == "after-pickup"))
    measurements = {}
    if stage == "before-pickup":
        capture("handoff-before-pickup", use(534, start, False))
        last = "handoff-before-pickup"
    else:
        capture("handoff-after-pickup", lambda f: in_harbor(f) and has_wire(f, True))
        capture("handoff-after-give", use(534, "handoff-after-pickup", False))
        capture("handoff-after-repeat-give", use(534, "handoff-after-give", False))
        predicate = lambda f: in_harbor(f) and has_wire(f, False)
        slot = save("handoff-", "Lighthouse borrowed wire", predicate)
        digest = sha256(slot.read_bytes()).hexdigest()
        reload(slot)
        capture("handoff-after-native-load", predicate, timeout=75)
        capture("handoff-after-return", use(562, "handoff-after-native-load", True))
        capture("handoff-after-repeat-return", use(562, "handoff-after-return", True))
        assert sha256(slot.read_bytes()).hexdigest() == digest
        last = "handoff-after-repeat-return"
        measurements = {"native_save_sha256": digest,
                        "stages": observe_inventory_handoffs(output, wire, (key, note))}
    expected = stage == "after-pickup"
    _walk_click(*open_door_center(output, last))
    capture("handoff-workshop-" + stage,
            lambda f: close_rgb(scene_pixel(output, f), (120, 70, 180)) and has_wire(f, expected)
                      and all(max(inventory_slot_marker_pixels(output, f, rgb)) >= 40 for rgb in controls))
    return measurements


def run(evidence):
    browser = json.loads((evidence / "browser-inventory-handoff.json").read_text())
    saved = evidence / "lighthouse-inventory-handoff.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    assert hashes == browser["linked_sha256"]
    native = play_lighthouse(game, evidence / "native", reward_rgb=(255, 220, 75),
                             bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                             workshop_handoff_observer=observe)
    codes = [native.get("uninterrupted_native_ending_exit_code"),
             native.get("loaded_native_ending_exit_code")]
    assert native["passed"] and codes == [0, 0] and native["recipe_combined"]
    (evidence / "native-inventory-handoff.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": codes,
        "handoff": native["workshop_handoff_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
