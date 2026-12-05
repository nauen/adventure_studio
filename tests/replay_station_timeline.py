"""Replay the exact Studio-linked control and timeline edit in stock ScummVM."""
from array import array
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from station_st06_actor_tone_contract import prove_actor_shift, prove_replaced_tone
from station_st06_timeline_oracle import compare_linked_export, compare_reports, compare_traces

RATE = 44100


def signal_phase(folder, frames, name):
    gesture = next(f for f in frames if (f["evacuation"]["camera"] or 0) >= 460
                   and f["evacuation"]["signal_pixels"] >= 120)
    stop = next(f for f in reversed(frames) if f["seconds"] <= gesture["seconds"] - 2)
    raw = (folder / name).read_bytes()[frames[0]["pcm_offset"]:stop["pcm_offset"]]
    if len(raw) % 4:
        raise AssertionError("Native audio capture is not complete stereo PCM")
    (folder / (name.rsplit(".", 1)[0] + "-signal-only.raw")).write_bytes(raw)
    samples = array("h")
    samples.frombytes(raw)
    if sys.byteorder == "big":
        samples.byteswap()
    return samples[::2], samples[1::2]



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
        report = play_station(game, folder, game / "project.json", capture_rate=RATE)
        assert report["passed"], f"The stock {label} run did not finish"
        assert {name: sha256((game / name).read_bytes()).hexdigest() for name in hashes} == hashes
    control, edited = evidence / "control", evidence / "edited"
    compare_reports(control / "station-report.json", edited / "station-report.json")
    compare_traces(control / "station-evacuation-traces.json", edited / "station-evacuation-traces.json")
    traces = tuple(json.loads((p / "station-evacuation-traces.json").read_text()) for p in (control, edited))
    actor, tones = {}, {}
    for branch, raw in (("evacuation-normal", "station-alarm.raw"),
                        ("evacuation-skipped", "station-evacuation-skipped.raw")):
        baseline, updated = (trace[branch] for trace in traces)
        actor[branch] = prove_actor_shift(baseline, updated)
        tones[branch] = prove_replaced_tone(signal_phase(control, baseline, raw),
                                            signal_phase(edited, updated, raw), RATE)

    native_note = evidence / "native-station-timeline.json"
    pending = native_note.with_suffix(".pending")
    pending.write_text(json.dumps({"passed": True, "linked_sha256": hashes, "actor_world_x": actor,
                                   "sound_levels": tones}, indent=2) + "\n")
    compare_linked_export(evidence / "station-reopened.studio.json", evidence / "adventure.zip",
                          browser_note, pending)
    pending.replace(native_note)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
