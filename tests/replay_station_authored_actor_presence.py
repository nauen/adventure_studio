"""Require both Actor cases and continued sound/ending behavior in the exact Browser export."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from adventure_studio.scumm_station_probe import EVACUATION_CLICK, LAUNCH_CLICK, PANELS, run as play_station
from probe_station_actor_presence_two_rooms import airlock, service
from replay_station_authored_sound_condition import observe as sound_status


def service_with_reset(output, process):
    return service(output, process, restore_target=PANELS["alarm"][2])


def actor_then_sound(output, process):
    actor = airlock(output, process, activate_target=LAUNCH_CLICK, check_target=EVACUATION_CLICK)
    sound = sound_status(output, process)
    return {"actor": actor, "sound": sound}


def run(evidence):
    browser = json.loads((evidence / "browser-native-actor-presence.json").read_text())
    saved = evidence / "station-native-actor-presence.studio.json"
    assert browser["passed"] and sha256(saved.read_bytes()).hexdigest() == browser["saved_sha256"]
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(bundle.read(name))
    hashes = {n: sha256((game / n).read_bytes()).hexdigest() for n in ("tentacle.000", "tentacle.001")}
    assert hashes == browser["linked_sha256"]
    result = play_station(game, evidence / "gameplay", game / "project.json",
                          service_observer=service_with_reset, airlock_pacing_observer=actor_then_sound)
    codes = [result.get("normal_native_ending_exit_code"), result.get("loaded_native_ending_exit_code")]
    assert result["passed"] and codes == [0, 0], f"Original Station endings changed: {codes}"
    (evidence / "native-actor-presence.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": codes,
        "service_observations": result["service_observation"],
        "airlock_observations": result["airlock_pacing_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
