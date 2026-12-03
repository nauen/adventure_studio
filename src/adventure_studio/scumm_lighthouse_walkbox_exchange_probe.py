"""Verify the Chrome-linked resources and play the exchanged Workshop in ScummVM."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from .scumm_binary import _descendants, parse_chunks
from .scumm_boxedit_io import read_boxedit


def verify_linked_room(raw: bytes, downloaded: bytes) -> dict:
    resource = read_boxedit(downloaded)
    uppercase = resource.variant == "BOXD" and resource.reserved_zero is not None
    if (not resource.compiler_bundle and not uppercase
            or resource.matrix_bytes is None or resource.scale_bytes is None):
        raise ValueError("A complete boxd or BOXD room resource with BOXM and SCAL is required")
    expected = tuple(replace(box, name=b"") for box in resource.boxes)
    decoded = bytes(byte ^ 0x69 for byte in raw)
    candidates = []
    for room in _descendants(parse_chunks(raw, xor_key=0x69)):
        if room.tag != "ROOM":
            continue
        chunks = [room.find(tag) for tag in ("BOXD", "BOXM", "SCAL")]
        if not all(len(matches) == 1 for matches in chunks):
            continue
        box, = chunks[0]
        if box.size != 10 + 20 * (len(expected) + 1):
            continue
        geometry = read_boxedit(decoded[box.offset:box.end])
        if geometry.boxes == expected:
            candidates.append(read_boxedit(b"".join(decoded[c.offset:c.end] for (c,) in chunks)))
    if len(candidates) != 1:
        raise ValueError("Expected one linked room with the downloaded walkbox geometry and values")
    linked, = candidates
    if uppercase and linked.reserved_zero != resource.reserved_zero:
        raise ValueError("Linked BOXD did not keep the original reserved box zero")
    if linked.matrix_bytes != resource.matrix_bytes:
        raise ValueError("Linked BOXM is not byte-identical to the downloaded room routes")
    if linked.scale_bytes != resource.scale_bytes:
        raise ValueError("Linked SCAL is not byte-identical to the downloaded scale")
    return {"first_box": [list(point) for point in linked.boxes[0].corners],
            "scale_word": linked.boxes[0].scale_word,
            "matrix_bytes": linked.matrix_bytes.hex(), "scale_bytes": linked.scale_bytes.hex(),
            **({"reserved_zero": linked.reserved_zero.hex()} if uppercase else {})}


def run(evidence: Path) -> dict:
    from .scumm_dialogue_probe import run as play_lighthouse

    report_path = evidence / "native-walkbox-exchange.json"
    report_path.unlink(missing_ok=True)
    browser = json.loads((evidence / "browser-walkbox-exchange.json").read_text())
    resource = (evidence / "workshop-downloaded.box").read_bytes()
    if (browser.get("passed") is not True or browser.get("room") != "Workshop"
            or browser.get("left_x") != 56 or browser.get("scale") != [80, 80, 240, 145]
            or browser.get("resource_sha256") != sha256(resource).hexdigest()):
        raise ValueError("Chrome exchange evidence or the downloaded author file does not match")
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(evidence / "adventure.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            data = archive.read(name)
            (game / name).write_bytes(data)
            if name in ("tentacle.000", "tentacle.001"):
                hashes[name] = sha256(data).hexdigest()
    if browser.get("linked_sha256") != hashes:
        raise ValueError("ScummVM must play exactly the linked browser bytes")
    report = {"passed": False, "linked_sha256": hashes}
    try:
        report["resources"] = verify_linked_room((game / "tentacle.001").read_bytes(), resource)
        if report["resources"]["first_box"][0][0] != 56 or report["resources"]["scale_word"] != 0x8000:
            raise ValueError("The linked workshop lost its imported edge or scale reference")
        gameplay = play_lighthouse(game, evidence / "gameplay", reward_rgb=(255, 220, 75),
                                  bound_actor_rgb=(195, 40, 45),
                                  bound_actor_region=(192, 184, 832, 472),
                                  workshop_exchange_scale=True)
        for key in ("native_workshop_boundary_x", "native_workshop_exchange_scale"):
            report[key] = gameplay.get(key)
        if {name: sha256((game / name).read_bytes()).hexdigest() for name in hashes} != hashes:
            raise RuntimeError("The linked game changed on disk during the native replay")
        report["passed"] = gameplay.get("passed") is True
        return report
    finally:
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m adventure_studio.scumm_lighthouse_walkbox_exchange_probe EVIDENCE")
    result = run(Path(sys.argv[1]))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
