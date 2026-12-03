"""Verify the exact Studio-linked custom font in stock v6 gameplay."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from .scumm_dialogue_probe import lighthouse_caption_ink, run as play_lighthouse
from .scumm_project import parse_document


def _caption_signature(folder, harbor):
    ready = lighthouse_caption_ink(folder / "scummvm-harbor-return.png", harbor)
    caption = lighthouse_caption_ink(folder / "scummvm-harbor-before-light-caption.png", harbor)
    pixels = caption - ready
    if len(pixels) < 40:
        raise RuntimeError("Caption evidence is absent")
    left = min(x for x, _ in pixels)
    top = min(y for _, y in pixels)
    return {(x - left, y - top) for x, y in pixels}


def run(evidence: Path, baseline: Path) -> dict:
    # This diagnostic consumes the standard exporter output of the frozen
    # Chrome-saved project; it does not claim a browser-triggered export.
    browser = json.loads((evidence / "compiler-char-assignment.json").read_text())
    font = (evidence / "custom-lighthouse.char").read_bytes()
    if not browser["passed"] or sha256(font).hexdigest() != browser["char_sha256"]:
        raise ValueError("The exact browser-assigned CHAR is missing")
    game = evidence / "game"
    game.mkdir(exist_ok=True)
    hashes = {}
    with ZipFile(evidence / "adventure.zip") as archive:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            data = archive.read(name)
            (game / name).write_bytes(data)
            if name in ("tentacle.000", "tentacle.001"):
                hashes[name] = sha256(data).hexdigest()
    if hashes != browser["linked_sha256"]:
        raise ValueError("ScummVM must use the exact browser-linked resources")
    document = parse_document((game / "project.json").read_text())
    if document.custom_charset is None or document.custom_charset.char_bytes != font:
        raise ValueError("The linked project lost the custom font")
    native = bytes(byte ^ 0x69 for byte in (game / "tentacle.001").read_bytes())
    if font not in native:
        raise ValueError("The linked game lost the exact CHAR resource")

    output = evidence / "gameplay"
    passed = play_lighthouse(game, output, reward_rgb=(255, 220, 75),
                           bound_actor_rgb=(195, 40, 45),
                           bound_actor_region=(192, 184, 832, 472))
    normal = passed.get("uninterrupted_native_ending_exit_code")
    restored = passed.get("loaded_native_ending_exit_code")
    if not passed["passed"] or (normal, restored) != (0, 0):
        raise RuntimeError("Both original Lighthouse endings must still run")
    harbor = next(room for room in document.rooms if room.name == "Harbor")
    original, styled = _caption_signature(baseline, harbor), _caption_signature(output, harbor)
    intersection = len(original & styled) / len(original | styled)
    if intersection >= 0.9:
        raise RuntimeError("The authored font did not visibly change the native caption")
    report = {"passed": True, "linked_sha256": hashes, "char_sha256": browser["char_sha256"],
              "caption_original_ink": len(original), "caption_custom_ink": len(styled),
              "caption_overlap": intersection, "uninterrupted_exit": normal, "loaded_exit": restored}
    (evidence / "native-custom-char.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
