"""Verify the restored mask in the exact browser-linked Lighthouse game."""

from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys
from zipfile import ZipFile

from adventure_studio.scumm_dialogue_probe import run as play_lighthouse
from adventure_studio.scumm_zplane_decode import decode_zplane


def run(evidence: Path):
    browser = json.loads((evidence / "browser-zplane-exchange.json").read_text())
    output = evidence / "game"
    output.mkdir(exist_ok=True)
    with ZipFile(evidence / "adventure.zip") as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (output / name).write_bytes(bundle.read(name))
    hashes = {name: sha256((output / name).read_bytes()).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    if not browser["passed"] or hashes != browser["linked_sha256"]:
        raise ValueError("The exact browser-linked Lighthouse game is required.")
    decoded = (output / "tentacle.001").read_bytes().translate(bytes(n ^ 0x69 for n in range(256)))
    start = decoded.index(b"ZP01")
    assert decoded.find(b"ZP01", start+4) < 0
    size, = unpack_from(">I", decoded, start+4)
    native = decoded[start:start+size]
    mask = decode_zplane(native, *browser["size"])
    assert mask.pixels.count(1) == 7616
    assert sha256(mask.pixels).hexdigest() == browser["pixel_sha256"]
    assert sha256(native).hexdigest() == "d962ba0110999336409c17dc3d06711f8500125b4614452a1ebeb1fb6787043c"
    (evidence / "native-restored-mask.zp01").write_bytes(native)

    outcome = play_lighthouse(output, evidence / "gameplay", reward_rgb=(255, 220, 75),
                              bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472))
    endings = [outcome["uninterrupted_native_ending_exit_code"], outcome["loaded_native_ending_exit_code"]]
    if not outcome["passed"] or endings != [0,0]:
        raise AssertionError(f"Original Lighthouse endings changed: {endings}")
    (evidence / "native-zplane-exchange.json").write_text(json.dumps({
        "passed": True, "linked_sha256": hashes, "ending_exit_codes": endings, "pixel_sha256": browser["pixel_sha256"],
        "occluding_pixels": mask.pixels.count(1), "native_sha256": sha256(native).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
