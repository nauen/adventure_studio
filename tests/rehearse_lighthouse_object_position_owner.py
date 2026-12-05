"""Model-only guard regression: the Wire stops having a local position when picked up."""
import json
import os
from pathlib import Path
import sys
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _click, _run, run
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, set_sequence_condition
from lighthouse_inventory_condition_contract import MARKER, COLORS
from replay_lighthouse_inventory_condition import select_pull

POINT = (192+2*MARKER[0],184+2*MARKER[1])
NEUTRAL = (150,110,90)
CONTROL = (208,224)
WORKSHOP = (120,70,180)


def observe(output, process, stage):
    def receive(label, expected, stable=0.0):
        deadline = time.monotonic() + 8
        first = None
        while time.monotonic() < deadline:
            assert process.poll() is None
            shot = ImageGrab.grab().convert("RGB")
            assert close_rgb(shot.getpixel(CONTROL), WORKSHOP, 6), "Object response left the workshop"
            actual = shot.getpixel(POINT)
            if close_rgb(actual, expected, 6):
                now = time.monotonic()
                first = now if first is None else first
                if now-first >= stable:
                    shot.save(output / f"object-position-owner-{stage}-{label}.png")
                    return actual
            else:
                first = None
            time.sleep(.09)
        shot.save(output / f"object-position-owner-{stage}-{label}-last.png")
        raise AssertionError(f"{stage} {label}: {actual}, wanted {expected}")

    # Clear the prior successful marker before checking the two branches.
    _click(238,562)
    time.sleep(.3)
    _click(448,400)
    _run(["xdotool", "mousemove", "10", "10"])
    reset = receive("reset", NEUTRAL)
    select_pull(output, f"object-position-owner-{stage}")
    _click(448,400)
    _run(["xdotool", "mousemove", "10", "10"])
    outcome = receive("response", COLORS[False] if stage == "before" else NEUTRAL,
                      stable=.7 if stage != "before" else 0)
    return {"reset":reset,"outcome":outcome}


def rehearse(source, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(source.read_text())
    room = next(r for r in parse_document(raw).rooms if r.name == "Workshop")
    slot = room.pixels[MARKER[1]*room.geometry.room_width+MARKER[0]]
    assert room.palette[slot] == NEUTRAL
    raw = append_sequence_step(raw,"Workshop","Back2","Close","Raumfarbe setzen",None,None,None,
                               slot,subtitle="#966e5a")
    for choice, rgb in [("<",COLORS[False]),(">=",COLORS[True])]:
        color = "#"+"".join(f"{n:02x}" for n in rgb)
        raw = append_sequence_step(raw,"Workshop","Back2","Pull","Raumfarbe setzen",None,None,None,
                                   slot,subtitle=color)
        raw = set_sequence_condition(raw,"Workshop|Back2|Pull","native:object-position-x:Wire",120,choice)
    linked = export_native_project(raw,Path(os.environ["ADVENTURE_STUDIO_SCUMMC"]),
                                   output/'model-fixture.zip',story_raw=story)
    game = output/'game'
    with ZipFile(linked) as bundle:
        for name in ("tentacle.000","tentacle.001","project.json","game-goal.json"):
            bundle.extract(name,game)
    result = run(game,output/'observations',reward_rgb=(255,220,75),bound_actor_rgb=(195,40,45),
                 bound_actor_region=(192,184,832,472),workshop_inventory_observer=observe)
    codes = [result.get("uninterrupted_native_ending_exit_code"),result.get("loaded_native_ending_exit_code")]
    assert result["passed"] and codes == [0,0]
    (output/'model-fixture-only.json').write_text(json.dumps({
        "model_fixture_only":True,"observations":result["workshop_inventory_observation"],
        "ending_exit_codes":codes,
    },indent=2))


if __name__ == "__main__":
    rehearse(Path(sys.argv[1]),Path(sys.argv[2]))
