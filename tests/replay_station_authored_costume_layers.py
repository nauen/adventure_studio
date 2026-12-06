"""Show the authored signal layer while the pilot walks in the exact Chrome export."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station


def observe_layers(traces):
    normal = traces["evacuation-normal"]
    result = []
    # Restrict to actual motion with authentic costume pixels. The stock
    # gesture is only performed later, at x≈504 in the right-hand bay.
    for sample in normal:
        view = sample["evacuation"]
        if (view["camera"] is not None and view["camera"] >= 460
                and view["pilot_x"] is not None and abs(view["pilot_x"] - 504) <= 6):
            break  # Only the outward east-facing walk, never the existing gesture or return.
        if (view["pilot_x"] is not None and 180 < view["pilot_x"] < 440
                and view["camera"] is not None and 175 < view["camera"] < 460
                and view["pilot_pixels"] >= 500):
            result.append({"image": sample["frame"], "x": view["pilot_x"],
                           "body_pixels": view["pilot_pixels"],
                           "signal_pixels": view["signal_pixels"]})
    on = [sample for sample in result if sample["signal_pixels"] >= 120]
    off = [sample for sample in result if sample["signal_pixels"] < 10]
    assert on and off, "During walking the added signal layer must appear and disappear while the body stays visible."
    return {"visible_while_walking": on[0], "hidden_while_walking": off[0],
            "matching_signal_frames": len(on), "matching_body_only_frames": len(off)}


def run(browser, output):
    archive = browser / "adventure.zip"
    saved = browser / "station-costume-layers.studio.json"
    proof = json.loads((browser / "browser-costume-layers.json").read_text())
    assert proof["passed"] and sha256(saved.read_bytes()).hexdigest() == proof["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == proof["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == proof["linked_sha256"]
    endings = output / "both-endings"
    report = play_station(game, endings, game / "project.json")
    assert report["passed"] and report["native_both_endings_same_visible_consequence"]
    assert report["native_checkpoint_unchanged"]
    traces = json.loads((endings / "station-evacuation-traces.json").read_text())
    marks = observe_layers(traces)
    (output / "native-costume-author-layers.json").write_text(json.dumps({
        **proof, "marks": marks, "both_endings_passed": True, "checkpoint_unchanged": True,
    }, indent=2) + "\n")

if __name__ == "__main__":
    run(*map(Path,sys.argv[1:]))
