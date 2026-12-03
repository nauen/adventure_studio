"""Replay distinct native Use operands and state alternatives in stock ScummVM."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_dialogue_probe import _run, color_mask
from adventure_studio.scumm_launch import INVENTORY_REGION, authored_item_center, close_rgb
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    author_use_consumption, duplicate_sequence_variant, replace_sequence_step,
    sequence_choices, set_sequence_condition,
)
from test_multiple_use_rules import authored_use_project
from test_source_bound_use import source_bound_game


ALTERNATIVE_MODES = {"positive": 1, "negative": -1}


def alternatives_game(mode):
    story, raw = source_bound_game()
    a = "Workshop|Console|Use|item:TokenA"
    b = "Workshop|Console|Use|item:TokenB"
    # B independently unlocks the game state without giving either of A's rewards.
    raw = replace_sequence_step(raw, b, 0, "Spielvariable setzen", None, None,
                                "var:Mode", ALTERNATIVE_MODES[mode])
    raw = set_sequence_condition(raw, a + "|var:Enabled|1", "var:Enabled", 1,
                                 second_target="var:Mode", second_value=1, second_operator=">=")
    positive = next(identity for _, identity in sequence_choices(raw) if identity.startswith(a + "|"))
    raw = duplicate_sequence_variant(raw, positive, "var:Enabled", 1,
                                     second_target="var:Mode", second_value=-1, second_operator="<=")
    negative = next(identity for _, identity in sequence_choices(raw)
                    if identity.startswith(a + "|") and identity != positive)
    raw = replace_sequence_step(raw, negative, 0, "Gegenstand aufnehmen",
                                None, None, "RewardB", None)
    return story, raw


def author(output, bound=False, variant=None):
    if variant is not None:
        story, raw = alternatives_game(variant)
    elif bound:
        story, raw = source_bound_game()
    else:
        story, raw = authored_use_project()
        for item in ("TokenA", "TokenB"):
            raw = author_use_consumption(raw, "Workshop", "Console", True, item_id=item)
    saved = canonical_studio_project(story, raw)
    reopened_story, reopened_native = parse_studio_project(saved)
    if reopened_story != story or reopened_native != raw:
        raise RuntimeError("Shared Use target did not roundtrip through Studio")
    output.mkdir(parents=True, exist_ok=True)
    (output / "multiple-use.studio.json").write_text(saved, encoding="utf-8")
    (output / "project.json").write_text(raw, encoding="utf-8")
    export_document(parse_document(raw), output / "resources")


def replay(game, project_path, output, mode):
    reverse = mode == "reverse"
    alternative = mode in ALTERNATIVE_MODES
    bound = mode == "bound"
    room, = parse_document(project_path.read_text(encoding="utf-8")).rooms
    hotspots = {h.id: h for h in room.hotspots}
    colors = {h.id: room.palette[h.sprite_pixels[0]] for h in room.hotspots if h.pickup}
    owned = set()
    output.mkdir(parents=True, exist_ok=True)
    saves = output / "saves"
    saves.mkdir(exist_ok=True)
    report = {"mode": mode, "reverse": reverse, "passed": False, "checks": []}

    def click(x, y):
        _run(["xdotool", "mousemove", str(x), str(y), "sleep", "0.15", "click", "1"], timeout=5)

    def center(item):
        h = hotspots[item]
        return 192 + 2*h.x + h.width, 184 + 2*h.y + h.height

    def park():
        _run(["xdotool", "mousemove", "900", "650"])

    def wait(label, seconds=45):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Interpreter quit before {label}: {process.returncode}")
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            image.save(output / f"scummvm-{label}.png")
            if (close_rgb(image.getpixel((208,224)), room.palette[0], 8)
                    and all((color_mask(image, INVENTORY_REGION, rgb, 15).histogram()[255] >= 40)
                            == (key in owned) for key, rgb in colors.items())):
                report["checks"].append(label)
                return
            time.sleep(.25)
        raise RuntimeError(f"Shared Use target inventory did not reach {label}: {sorted(owned)}")

    def pickup(item):
        click(328, 506)
        time.sleep(.3)
        click(*center(item))
        park()
        owned.add(item)
        wait(item + "-picked")

    def use(item, target, label, consume=False, reward=None):
        wait(label + "-before")
        icon = authored_item_center(output, label + "-before", colors[item], inventory=True)
        click(408, 506)
        time.sleep(.3)
        click(*icon)
        time.sleep(.3)
        click(*center(target))
        park()
        if consume:
            owned.remove(item)
        else:
            time.sleep(5)
        if reward:
            owned.add(reward)
        wait(label + "-after")
        time.sleep(5)

    with (output / "scummvm.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            ["scummvm", f"--path={game.resolve()}", f"--savepath={saves.resolve()}",
             f"--config={(output / 'scummvm.ini').resolve()}", "tentacle"],
            stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait("start", seconds=60)
            time.sleep(3)
            for item in ("TokenA", "TokenB", "WrongToken", "FinishKey"):
                pickup(item)
            use("WrongToken", "Console", "wrong")
            if alternative:
                use("TokenA", "Console", "no-matching-guard")
                order = ("TokenB", "TokenA")
                use("TokenB", "Console", "other-source", consume=True)
                reward = "RewardA" if mode == "positive" else "RewardB"
                use("TokenA", "Console", mode + "-guard", consume=True, reward=reward)
                report["selected_reward"] = reward
            elif bound:
                use("TokenA", "Console", "guard-blocked")
                order = ("TokenB", "TokenA")
                use("TokenB", "Console", "TokenB", consume=True, reward="RewardB")
                use("TokenA", "Console", "TokenA", consume=True, reward="RewardA")
            else:
                order = ("TokenB", "TokenA") if reverse else ("TokenA", "TokenB")
                for item in order:
                    use(item, "Console", item, consume=True)
            wait("ready-to-end")
            icon = authored_item_center(output, "ready-to-end", colors["FinishKey"], inventory=True)
            click(408, 506)
            time.sleep(.3)
            click(*icon)
            time.sleep(.3)
            click(*center("DoorLocalFinish"))
            park()
            code = process.wait(timeout=45)
            if code != 0:
                raise RuntimeError(f"Native ending exited with {code}")
            report.update(passed=True, order=order, native_exit_code=code, remaining=sorted(owned))
        finally:
            (output / "multiple-use-report.json").write_text(json.dumps(report, indent=2) + "\n")
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] in ("author", "author-bound"):
        author(Path(sys.argv[2]), bound=sys.argv[1] == "author-bound")
    elif len(sys.argv) == 4 and sys.argv[1] == "author-alternatives" and sys.argv[3] in ALTERNATIVE_MODES:
        author(Path(sys.argv[2]), variant=sys.argv[3])
    elif len(sys.argv) == 5 and sys.argv[4] in ("forward", "reverse", "bound", *ALTERNATIVE_MODES):
        replay(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        raise SystemExit("Usage: author|author-bound OUTPUT | author-alternatives OUTPUT positive|negative | GAME PROJECT.json EVIDENCE forward|reverse|bound|positive|negative")
