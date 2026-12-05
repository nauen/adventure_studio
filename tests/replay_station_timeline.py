"""Replay the exact Studio-linked control and timeline edit in stock ScummVM."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from station_st06_timeline_oracle import compare_linked_export, compare_reports, compare_traces


def run(evidence):
    browser_note = evidence / "browser-station-timeline.json"
    browser = json.loads(browser_note.read_text())
    assert browser["passed"], "A successful real Studio run is required"
    for label, archive, hash_key in (("control", "control.zip", "control_sha256"),
                                     ("edited", "adventure.zip", "linked_sha256")):
        folder = evidence / label
        game = folder / "game"
        game.mkdir(parents=True, exist_ok=True)
        with ZipFile(evidence / archive) as bundle:
            for name in ("project.json", "story.json", "game-goal.json", "tentacle.000", "tentacle.001"):
                (game / name).write_bytes(bundle.read(name))
        hashes = {name: sha256((game / name).read_bytes()).hexdigest()
                  for name in ("tentacle.000", "tentacle.001")}
        assert hashes == browser[hash_key], f"Wrong {label} game"
        report = play_station(game, folder, game / "project.json")
        assert report["passed"], f"The stock {label} run did not finish"
        assert {name: sha256((game / name).read_bytes()).hexdigest() for name in hashes} == hashes
    control, edited = evidence / "control", evidence / "edited"
    compare_reports(control / "station-report.json", edited / "station-report.json")
    compare_traces(control / "station-evacuation-traces.json", edited / "station-evacuation-traces.json")
    native_note = evidence / "native-station-timeline.json"
    native_note.write_text(json.dumps({"passed": True, "linked_sha256": hashes}, indent=2) + "\n")
    compare_linked_export(evidence / "station-reopened.studio.json", evidence / "adventure.zip",
                          browser_note, native_note)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
