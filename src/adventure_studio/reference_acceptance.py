"""Check that each reference replay finished against unchanged linked resources.

This verifies reports emitted by the actual native probes. It is not a
replacement for running them, and does not synthesize gameplay evidence.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


LINKED_FILES = ("tentacle.000", "tentacle.001", "game-goal.json")


def linked_digests(game: Path) -> dict[str, str]:
    result = {}
    for name in LINKED_FILES:
        path = game / name
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"Missing linked resource: {name}")
        result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _read_report(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"Missing or invalid evidence: {path.name}") from error
    if not isinstance(data, dict):
        raise ValueError(f"Invalid evidence object: {path.name}")
    return data


def record_linked_game(game: Path, evidence: Path) -> None:
    digests = linked_digests(game)
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "linked-before.json").write_text(
        json.dumps(digests, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def _require(report: dict, fields: tuple[str, ...], label: str) -> None:
    missing = [field for field in fields if report.get(field) is not True]
    if missing:
        raise ValueError(f"{label}: missing successful checks: {', '.join(missing)}")


def verify_reference(reference: str, game: Path, evidence: Path) -> dict:
    before = _read_report(evidence / "linked-before.json")
    after = linked_digests(game)
    if before != after:
        raise ValueError("Linked resources changed since compilation")
    verified = []
    if reference == "professor":
        for order in ("archive-first", "witness-first"):
            report = _read_report(evidence / order / "dialogue-report.json")
            _require(report, ("passed", "native_both_endings_from_same_checkpoint",
                              "loaded_witness_knowledge_restored",
                              "loaded_archive_knowledge_restored"), order)
            if report.get("professor_hint_order") != order:
                raise ValueError(f"Expected Professor replay order: {order}")
            verified.append(order)
    elif reference == "station":
        report = _read_report(evidence / "station-report.json")
        _require(report, ("passed", "native_checkpoint_unchanged",
                          "native_loaded_alarm_inventory_power_cooling",
                          "native_loaded_timeout_and_retry_succeeded",
                          "native_evacuation_normal_and_escape_same_state",
                          "native_both_paths_reached_ending_from_pre_window_checkpoint",
                          "native_both_endings_same_visible_consequence"), reference)
        verified.append(reference)
    else:
        raise ValueError(f"Unknown reference: {reference}")
    return {"reference": reference, "verified_replays": verified,
            "linked_sha256": after}


def main() -> int:
    if len(sys.argv) != 5 or sys.argv[1] not in ("record", "verify"):
        raise SystemExit("Usage: python -m adventure_studio.reference_acceptance record|verify professor|station GAME EVIDENCE")
    operation, reference = sys.argv[1:3]
    if reference not in ("professor", "station"):
        raise ValueError(f"Unknown reference: {reference}")
    game, evidence = map(Path, sys.argv[3:5])
    if operation == "record":
        record_linked_game(game, evidence)
    else:
        result = verify_reference(reference, game, evidence)
        (evidence / "reference-report.json").write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
