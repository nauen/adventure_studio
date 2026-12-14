"""Mechanism probe only: two named targets and shared native save directory."""
from configparser import ConfigParser
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile

BUNDLES = {
    "studio-station": ("Station 7", "b62be5e1307e7b5c420b0e34edf2881702a105712ed355fc6cabc2fc3a10ae2f"),
    "studio-professor": ("Der verschwundene Professor", "703bf98534969816d7cb4b4128a85acfb32a6281f8d757b9979e9e945d101d16"),
}
FILES = ("tentacle.000", "tentacle.001")


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare(output, archives):
    output.mkdir(parents=True, exist_ok=True)
    saves = output / "saves"
    saves.mkdir()
    config = ConfigParser(interpolation=None)
    config["scummvm"] = {"autosave_period": "0", "savepath": str(saves.resolve())}
    hashes = {}
    for (target, (name, expected)), archive in zip(BUNDLES.items(), archives, strict=True):
        assert hash_file(archive) == expected
        directory = output / target
        directory.mkdir()
        with ZipFile(archive) as linked:
            for filename in FILES:
                (directory / filename).write_bytes(linked.read(filename))
        hashes[target] = {file: hash_file(directory / file) for file in FILES}
        config[target] = {"description": name, "path": str(directory.resolve()),
                          "engineid": "scumm", "gameid": "tentacle"}
    assert hashes["studio-station"] != hashes["studio-professor"]
    config_path = output / "scummvm.ini"
    with config_path.open("w") as config_file:
        config.write(config_file)
    return config_path, saves, hashes


def wait(process, callback, timeout=16):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        assert process.poll() is None, "ScummVM stopped"
        if value := callback():
            return value
        time.sleep(.15)
    raise AssertionError("Native game window or quick-save not observed")


def run(output, archives):
    from PIL import ImageGrab

    config, saves, games = prepare(output, archives)
    args = ["scummvm", f"--config={config.resolve()}", f"--savepath={saves.resolve()}"]
    library = subprocess.check_output([*args, "--list-targets"], text=True, timeout=15)
    (output / "targets.txt").write_text(library)
    for target, (description, _) in BUNDLES.items():
        assert target in library and description in library, library
    observed = {}
    for target in BUNDLES:
        slot = saves / f"{target}.s01"
        with (output / f"{target}.log").open("w") as log:
            process = subprocess.Popen([*args, "--music-driver=null", target],
                                       stdout=log, stderr=subprocess.STDOUT,
                                       env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
            try:
                def window():
                    return subprocess.run(["xdotool", "search", "--onlyvisible", "--pid", str(process.pid)],
                                          capture_output=True, timeout=5).returncode == 0

                wait(process, window)
                time.sleep(2)
                for _ in range(10):
                    subprocess.run(["xdotool", "key", "alt+1"], check=True, timeout=5)
                    time.sleep(.6)
                    if slot.is_file() and slot.stat().st_size:
                        break
                wait(process, lambda: slot.is_file() and slot.stat().st_size > 0)
                ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(output / f"{target}.png")
                observed[target] = hash_file(slot)
            finally:
                process.terminate()
                process.wait(timeout=10)
        for saved_target, digest in observed.items():
            assert hash_file(saves / f"{saved_target}.s01") == digest, "Another target rewrote its save"
    assert len(set(observed.values())) == 2
    assert {file.name for file in saves.glob("*.s01")} == {f"{target}.s01" for target in BUNDLES}
    (output / "targets-report.json").write_text(json.dumps({
        "engineid": "scumm", "gameid": "tentacle", "real_browser_packages": games,
        "distinct_slot_1_sha256": observed, "gui_registration_tested": False, "loaded_states_tested": False,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), tuple(map(Path, sys.argv[2:])))
