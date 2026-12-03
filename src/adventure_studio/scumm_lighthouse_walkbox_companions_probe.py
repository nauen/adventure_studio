"""Verify the assembled browser export against the accepted Original-BOXD game."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from .scumm_lighthouse_walkbox_exchange_probe import run as play_exchange, verify_linked_room


def run(evidence: Path, reference_zip: Path) -> dict:
    file = (evidence / "workshop-downloaded.box").read_bytes()
    browser = json.loads((evidence / "browser-walkbox-exchange.json").read_text())
    if (browser.get("passed") is not True or browser.get("missing_file_checks") != 2
            or browser.get("resource_sha256") != sha256(file).hexdigest()):
        raise ValueError("Missing or mismatched Chrome companion-file evidence.")
    parts = ("tentacle.000", "tentacle.001")
    with ZipFile(reference_zip) as previous:
        before = {p: previous.read(p) for p in parts}
    with ZipFile(evidence / "adventure.zip") as current:
        after = {p: current.read(p) for p in parts}
    hashes = {p: sha256(after[p]).hexdigest() for p in parts}
    if browser.get("linked_sha256") != hashes:
        raise ValueError("This is not the exact Chrome companion-file export.")
    linked = verify_linked_room(after["tentacle.001"], file)
    same_game = before == after
    result = {"runtime_files_identical_to_accepted_original_boxd": same_game,
              "linked_sha256": hashes, "resources": linked, "passed": False}
    try:
        if not same_game:
            converted = play_exchange(evidence)
            if converted.get("passed") is not True:
                raise RuntimeError("The exact companion-file game did not pass the native replay.")
        result["passed"] = True
        return result
    finally:
        (evidence / "native-walkbox-companions.json").write_text(json.dumps(result, indent=2) + "\n",
                                                               encoding="utf-8")


if __name__ == "__main__":
    result = run(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
