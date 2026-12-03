"""Use separately browser-exported Lighthouse variants to test fixed and slotted scale."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from .scumm_assets import _native_box_file
from .scumm_boxedit_io import read_boxedit
from .scumm_dialogue_probe import run as play_lighthouse
from .scumm_lighthouse_walkbox_exchange_probe import verify_linked_room
from .scumm_project import parse_document


def compare_scale_resources(fixed: bytes, slotted: bytes) -> None:
    a, b = read_boxedit(fixed), read_boxedit(slotted)
    if len(a.boxes) != 1 or len(b.boxes) != 1 or a.boxes[0].scale_word != 132 or b.boxes[0].scale_word != 0x8000:
        raise ValueError("Expected the same stored Workshop box with fixed 132 and perspective slot 1")
    if a != replace(b, boxes=(replace(b.boxes[0], scale_word=132),)):
        raise ValueError("Something other than the selected Walkbox scale changed")


def run(evidence: Path) -> dict:
    browser = json.loads((evidence / "browser-walkbox-scaling.json").read_text())
    output = evidence / "native-walkbox-scaling.json"
    output.unlink(missing_ok=True)
    data = {"passed": False}
    resources, projects, games = {}, {}, {}
    try:
        for mode, word in (("fixed", 132), ("slot", 0x8000)):
            game = evidence / f"game-{mode}"
            game.mkdir(exist_ok=True)
            games[mode] = game
            hashes = {}
            with ZipFile(evidence / f"lighthouse-scale-{mode}.zip") as archive:
                for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
                    payload = archive.read(name)
                    (game / name).write_bytes(payload)
                    if name in ("tentacle.000", "tentacle.001"):
                        hashes[name] = sha256(payload).hexdigest()
            if browser.get(mode, {}).get("linked_sha256") != hashes:
                raise ValueError(f"{mode}: ScummVM files must match the browser export")
            document = parse_document((game / "project.json").read_text())
            projects[mode] = document
            workshop = next(r for r in document.rooms if r.name == "Workshop")
            resources[mode] = _native_box_file(workshop)
            verified = verify_linked_room((game / "tentacle.001").read_bytes(), resources[mode])
            if verified["scale_word"] != word:
                raise ValueError(f"{mode}: ScummC did not link the selected BOXD scale")
            data[mode] = {"linked_sha256": hashes, "resources": verified}
        compare_scale_resources(resources["fixed"], resources["slot"])
        assert [r for r in projects["fixed"].rooms if r.name != "Workshop"] == [
            r for r in projects["slot"].rooms if r.name != "Workshop"]
        for mode, profile in (("fixed", "fixed"), ("slot", "perspective")):
            gameplay = play_lighthouse(games[mode], evidence / f"gameplay-{mode}", reward_rgb=(255, 220, 75),
                                      bound_actor_rgb=(195, 40, 45),
                                      bound_actor_region=(192, 184, 832, 472),
                                      workshop_exchange_scale=True, workshop_scale_profile=profile)
            if gameplay.get("passed") is not True:
                raise RuntimeError(f"{mode}: existing Lighthouse gameplay must still pass")
            data[mode]["pose"] = gameplay["native_workshop_exchange_scale"]
            data[mode]["ending"] = gameplay["native_ending_exit_code"]
            data[mode]["loaded_ending"] = gameplay["loaded_native_ending_exit_code"]
        data["passed"] = True
        return data
    finally:
        output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), indent=2))
