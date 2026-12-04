"""Source-only experiment: dirty the old eight-pixel strips before moving the object."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio import scumm_toolchain
from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from lighthouse_movable_lamp_observer import observe


def run(prior, output, scummc):
    saved = prior / "lighthouse-movable-lamp.studio.json"
    assert sha256(saved.read_bytes()).hexdigest() == "3ba412d57fbfed1938080f9a4aa2dd9d9a39cfdf080deb3cf13d05cea9570e9c"
    browser = json.loads((prior / "browser-movable-lamp.json").read_text())
    assert browser["passed"]
    assert browser["saved_sha256"] == sha256(saved.read_bytes()).hexdigest()
    stock_renderer = scumm_toolchain.inject_interaction_sequences
    edits = []

    def render(source, room, *args, **kwargs):
        rendered = stock_renderer(source, room, *args, **kwargs)
        if room == "LanternRoom":
            for x in (13, 20):
                old = f"            drawObjectAt(LampCover,{x},8);"
                assert rendered.count(old) == 1
                rendered = rendered.replace(old, "            setObjectState(LampCover,0);\n" + old)
                edits.append(x)
            (output / "LanternRoom-experiment.scc").write_text(rendered)
        return rendered

    output.mkdir(parents=True, exist_ok=True)
    story, raw = parse_studio_project(saved.read_text())
    with patch.object(scumm_toolchain, "inject_interaction_sequences", render):
        game_zip = export_native_project(raw, scummc, output / "adventure-source-experiment.zip",
                                         story_raw=story)
    assert edits == [13, 20]
    game = output / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(prior / "adventure.zip") as original, ZipFile(game_zip) as bundle:
        assert browser["linked_sha256"] == {n: sha256(original.read(n)).hexdigest() for n in names}
        for name in ("project.json", "story.json"):
            assert original.read(name) == bundle.read(name)
        for name in (*names, "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    native = play_lighthouse(game, output / "gameplay", reward_rgb=(255, 220, 75),
                             bound_actor_rgb=(195, 40, 45),
                             bound_actor_region=(192, 184, 832, 472), lantern_observer=observe)
    codes = [native.get("uninterrupted_native_ending_exit_code"),
             native.get("loaded_native_ending_exit_code")]
    assert native["passed"] and codes == [0, 0]
    (output / "native-object-redraw-experiment.json").write_text(json.dumps({
        "passed": True, "source_experiment_not_browser_export": True,
        "linked_sha256": {name: sha256((game / name).read_bytes()).hexdigest() for name in names},
        "ending_exit_codes": codes, "observations": native["lantern_action_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
