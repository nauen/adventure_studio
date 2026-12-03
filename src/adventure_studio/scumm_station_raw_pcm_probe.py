"""Measure a real Station 7 raw PCM cue and preserve both native ending replays."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from .scumm_project import SoundEffectStep, parse_document
from .scumm_raw_pcm_voc import encode_raw_pcm
from .scumm_station_probe import run as play_station


def run(evidence: Path) -> dict:
    browser = json.loads((evidence / "browser-raw-pcm.json").read_text())
    pcm = (evidence / "station-raw-signal.pcm").read_bytes()
    expected = encode_raw_pcm(pcm, 8000)
    if (browser.get("passed") is not True or browser.get("sound_id") != "RawSignal"
            or browser.get("native_hz") != 8000 or browser.get("pcm_sha256") != sha256(pcm).hexdigest()
            or browser.get("voc_sha256") != sha256(expected.data).hexdigest()):
        raise ValueError("Chrome did not retain the exact raw PCM and VOC bytes.")
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(evidence / "adventure.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            data = archive.read(name)
            (game / name).write_bytes(data)
            if name in ("tentacle.000", "tentacle.001"):
                hashes[name] = sha256(data).hexdigest()
    if hashes != browser.get("linked_sha256"):
        raise ValueError("The actual ScummVM input is not the browser-linked game.")
    document = parse_document((game / "project.json").read_text())
    asset, = (s for s in document.sound_assets if s.id == "RawSignal" and s.room == "Airlock")
    cue, = (s for s in document.interaction_sequences
            if (s.room, s.hotspot_id, s.verb) == ("Airlock", "EvacuationPanel", "Open"))
    if asset.voc != expected.data or cue.steps != (SoundEffectStep("RawSignal", "start"),):
        raise ValueError("Native project changed the prepared sound or its action.")
    gameplay = play_station(game, evidence / "gameplay", game / "project.json", raw_pcm=True)
    result = {"passed": gameplay["passed"], "linked_sha256": hashes, "raw_pcm_native": gameplay["raw_pcm_native"]}
    (evidence / "native-raw-pcm.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    result = run(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
