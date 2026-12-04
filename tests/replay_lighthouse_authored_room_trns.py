"""Verify the actual Browser-exported room TRNS and both Lighthouse endings."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from gradio_browser_lighthouse_room_trns import read_lighthouse_harbor_index


def run(evidence, baseline):
    report=json.loads((evidence/"browser-room-trns.json").read_text())
    assert report["passed"] and report["stored_index"]==report["linked_index"]==18
    assert sha256((evidence/"room-trns-configured.studio.json").read_bytes()).hexdigest()==report["saved_sha256"]
    output=evidence/"game"
    output.mkdir(exist_ok=True)
    names=("tentacle.000","tentacle.001")
    with ZipFile(evidence/"adventure.zip") as game:
        for name in (*names,"project.json","story.json","game-goal.json"):
            (output/name).write_bytes(game.read(name))
    hashes={name:sha256((output/name).read_bytes()).hexdigest() for name in names}
    assert hashes==report["linked_sha256"]
    result=(output/"tentacle.001").read_bytes()
    with ZipFile(baseline) as original:
        earlier=original.read("tentacle.001")
        assert original.read("tentacle.000")==(output/"tentacle.000").read_bytes()
    assert len(earlier)==len(result)
    changed=[i for i,(a,b) in enumerate(zip(earlier,result)) if a!=b]
    assert len(changed)==1 and earlier[changed[0]]^result[changed[0]]==18
    assert read_lighthouse_harbor_index(earlier)==0 and read_lighthouse_harbor_index(result)==18
    native=play_lighthouse(output,evidence/"gameplay",reward_rgb=(255,220,75),
                           bound_actor_rgb=(195,40,45),bound_actor_region=(192,184,832,472))
    codes=[native.get("uninterrupted_native_ending_exit_code"),native.get("loaded_native_ending_exit_code")]
    assert native["passed"] and codes==[0,0],codes
    (evidence/"native-room-trns.json").write_text(json.dumps({
        "passed":True,"linked_sha256":hashes,"metadata_changed_byte":changed[0],
        "linked_index":18,"ending_exit_codes":codes,
    },indent=2)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
