"""Probe two exact Adventure Studio exports in stock ScummVM, without launching."""
from configparser import ConfigParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

TITLE = "Station vor Zeitfenster"
ARCHIVES = {
    "lighthouse": "6eb44b370d87665e30ebc799b7caba35d3f637247005e4785536cb57bd473943",
    "station": "114c2f624a4b8975dba9bc2109b6a4e76958b6f816fc6f7b86922e3f1282eb12",
}


def run(lighthouse, station, station_proof, out):
    out.mkdir(parents=True)
    saves = out / "saves"
    saves.mkdir()
    config = out / "scummvm.ini"
    args = ["scummvm", f"--config={config.resolve()}", f"--savepath={saves.resolve()}"]

    def invoke(label, *options):
        called = subprocess.run([*args, *options], text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        (out / f"{label}.txt").write_text(called.stdout)
        called.check_returncode()
        return called.stdout

    games = {}
    for name, archive in (("lighthouse", lighthouse), ("station", station)):
        assert sha256(archive.read_bytes()).hexdigest() == ARCHIVES[name]
        game_dir = out / name
        game_dir.mkdir()
        with ZipFile(archive) as source:
            for part in ("tentacle.000", "tentacle.001", "tentacle.sou"):
                if part != "tentacle.sou" or part in source.namelist():
                    (game_dir / part).write_bytes(source.read(part))
        games[name] = game_dir.resolve()
        assert "scumm:tentacle" in invoke(f"detect-{name}", "--detect", f"--path={games[name]}")

    renamed = out / "renamed"
    renamed.mkdir()
    for part in games["station"].iterdir():
        (renamed / f"station7{part.suffix}").write_bytes(part.read_bytes())
    detection = invoke("detect-renamed", "--detect", f"--path={renamed.resolve()}")
    assert "could not find any game" in detection and "scumm:tentacle" not in detection

    invoke("add-lighthouse", "--add", "--game=scumm:tentacle", f"--path={games['lighthouse']}")
    invoke("add-station", "--add", "--game=scumm:tentacle", f"--path={games['station']}")
    installed = ConfigParser(interpolation=None)
    installed.read(config)
    detected_targets = {section: installed.get(section, "path", fallback="")
                        for section in installed.sections()
                        if installed.get(section, "gameid", fallback="") == "tentacle"}
    assert games["lighthouse"] in {Path(value) for value in detected_targets.values()}

    # Test the interpreter's save namespace in a scratch configuration only.
    # This proves aliases, not an automatically recognized custom game ID.
    targets = {"as-lighthouse": games["lighthouse"], "as-station7": games["station"]}
    manual = ConfigParser(interpolation=None)
    manual["scummvm"] = {"savepath": str(saves.resolve())}
    for target, path in targets.items():
        manual[target] = {"engineid": "scumm", "gameid": "tentacle", "path": str(path)}
    with config.open("w") as stream:
        manual.write(stream, space_around_delimiters=False)
    with ZipFile(station_proof) as proof:
        checkpoint = next(name for name in proof.namelist() if name.endswith("/tentacle.s01"))
        data = proof.read(checkpoint)
        assert sha256(data).hexdigest() == "fc90c989c48bfeb5bc0832a25ebfe96d242edaeebdd65d2e0350216793b1d886"
    save = saves / "as-station7.s01"
    save.write_bytes(data)
    listing = invoke("list-saves", "--list-saves")
    assert "Save states for target 'as-station7'" in listing
    assert "Save states for target 'as-lighthouse'" not in listing
    assert listing.count(TITLE) == 1 and save.read_bytes() == data
    (out / "player-identity.json").write_text(json.dumps({
        "passed": True, "stock_version": next(line for line in invoke("version", "--version").splitlines() if line.startswith("ScummVM ")),
        "renamed_bytes_detected": False, "registered_by_stock_add": detected_targets,
        "distinct_save_targets": list(targets), "checkpoint_sha256": sha256(data).hexdigest(),
        "separate_custom_game_id_verified": False,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
