"""Play the exact browser-authored MIDI-track project in stock ScummVM."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import run as play_station
from check_station_midi_prepared_audio import verify_edited_midi_markers


def run(evidence):
    browser = json.loads((evidence / "browser-midi-tracks.json").read_text())
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    names = ("tentacle.000", "tentacle.001")
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("project.json", "story.json", "game-goal.json", *names):
            (game / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((game / name).read_bytes()).hexdigest() for name in names}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact browser-linked resources are required.")
    sample = evidence.resolve() / "native-midi-preview.raw"
    font = next(iter(sorted(Path("/usr/share/sounds").rglob("*.sf2"))), None)
    if font is None:
        raise RuntimeError("The normal General MIDI test needs a SoundFont.")
    command = ["scummvm", f"--path={game.resolve()}", f"--savepath={evidence.resolve()}",
               f"--config={evidence.resolve() / 'midi-preview.ini'}", "--music-driver=fluidsynth",
               f"--soundfont={font}", "--music-volume=255", "--output-rate=44100", "tentacle"]
    with (evidence / "native-midi-preview.log").open("w") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env={
            **os.environ, "SDL_AUDIODRIVER": "disk", "SDL_DISKAUDIOFILE": str(sample)})
        try:
            time.sleep(14)
            if proc.poll() is not None or not sample.exists():
                raise RuntimeError("The exact game stopped or did not record audio.")
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=4)
    pcm = sample.read_bytes()
    markers = verify_edited_midi_markers(pcm[:len(pcm)//4*4])
    result = play_station(game, evidence / "gameplay", game / "project.json")
    exits = [result.get("normal_native_ending_exit_code"), result.get("loaded_native_ending_exit_code")]
    if not result["passed"] or exits != [0, 0]:
        raise RuntimeError(f"Original endings were not both reached: {exits}.")
    (evidence / "native-midi-tracks.json").write_text(json.dumps({
        "passed": True, "heard": markers, "linked_sha256": hashes, "ending_exit_codes": exits,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
