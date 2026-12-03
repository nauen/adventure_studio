"""Distinguish two original BOXD flags in a DOTT-profile stock v6 game."""

from __future__ import annotations

import json
from pathlib import Path
import sys

from .scumm_assets import destination_fixture, scrolling_fixture
from .scumm_binary import _descendants, parse_chunks
from .scumm_project import GameDocument, canonical_json, parse_document
from .scumm_room_visual_probe import black_costume_pixels, render_native_room
from .studio_sequences import author_room_box_connections, author_room_walkbox
from .studio_walkbox_lifecycle import author_room_walkbox_flag


def linked_box_data(raw: bytes) -> dict:
    """Extract the exact linked BOXD/BOXM for the two-box fixture above box zero."""
    decoded = bytes(byte ^ 0x69 for byte in raw)
    for room in _descendants(parse_chunks(raw, xor_key=0x69)):
        if room.tag != "ROOM":
            continue
        boxes, routes = room.find("BOXD"), room.find("BOXM")
        if len(boxes) != 1 or len(routes) != 1:
            continue
        box, = boxes
        data = decoded[box.offset + 8:box.end]
        if len(data) == 62 and int.from_bytes(data[:2], "little") == 3:
            matrix, = routes
            flag_index = 2 + 20 * 2 + 17
            return {"flags": data[flag_index], "other_boxd": (data[:flag_index] + data[flag_index + 1:]).hex(),
                    "boxm": decoded[matrix.offset + 8:matrix.end].hex()}
    raise ValueError("No matching three-entry BOXD and BOXM in the linked fixture")


def verify_flag_reachability(variants: dict) -> None:
    if set(variants) != {"open", "locked", "invisible", "cleared"}:
        raise ValueError("Both flags, the open baseline and the cleared control are required")
    intended = {"open": 0, "locked": 0x40, "invisible": 0x80, "cleared": 0}
    route = [[0, None, None], [None, 1, 2], [None, 1, 2]]
    baseline = variants["open"].get("linked", {})
    for name, result in variants.items():
        # Stock Actor::walkActor (v6) follows BOXM without consulting 0x40.
        # 0x80 instead filters the destination box in Actor::adjustXYToBeInBox.
        expected_reached = name != "invisible"
        if result.get("flags") != intended[name] or result.get("routes") != route:
            raise RuntimeError(f"{name}: probe did not keep the same explicit BOXM and expected flag")
        linked = result.get("linked", {})
        if (linked.get("flags") != intended[name]
                or any(not baseline.get(key) or linked.get(key) != baseline[key]
                       for key in ("other_boxd", "boxm"))):
            raise RuntimeError(f"{name}: linked BOXD or BOXM differed outside the expected flag")
        if result["frame_report"].get("scroll_color_signature_passed") is not expected_reached:
            raise RuntimeError(f"{name}: the actor did not show the expected movement in stock ScummVM")
        pixels = result.get("near_boundary_actor_pixels")
        if not expected_reached and (type(pixels) is not int or pixels < 80):
            raise RuntimeError(f"{name}: actor not visible at the near boundary")


def run(upstream: Path, generated: Path, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    evidence = output / "walkbox-flag-report.json"
    evidence.unlink(missing_ok=True)
    authored = canonical_json(GameDocument("walkbox_flags", (scrolling_fixture(), destination_fixture())))
    authored = author_room_walkbox(authored, "Harbor", 1, "0,70; 110,70; 110,150; 0,150")
    authored = author_room_walkbox(authored, "Harbor", 2, "110,70; 639,70; 639,150; 110,150")
    authored = author_room_box_connections(authored, "Harbor", "1-2")
    locked = author_room_walkbox_flag(authored, "Harbor", 2, "locked", True)
    invisible = author_room_walkbox_flag(authored, "Harbor", 2, "invisible", True)
    cleared = author_room_walkbox_flag(locked, "Harbor", 2, "locked", False)
    if cleared != authored:
        raise RuntimeError("Clearing the flag did not exactly restore the authored room document")
    variants = {}
    report = {"passed": False, "variants": variants}
    try:
        for name, raw in (("open", authored), ("locked", locked),
                          ("invisible", invisible), ("cleared", cleared)):
            (output / f"{name}-project.json").write_text(raw, encoding="utf-8")
            room = parse_document(raw).rooms[0]
            variants[name] = {
                "flags": room.walkboxes[1].flags,
                "routes": [list(row) for row in room.box_routes],
                **render_native_room(room, upstream, generated, output, name,
                                     allow_static_scene=name == "invisible"),
                "linked": linked_box_data((output / name / "tentacle.001").read_bytes()),
                "near_boundary_actor_pixels": black_costume_pixels(
                    output / f"{name}-screenshots" / "scummvm-end.png",
                    crop="250x155+200+300"),
            }
        verify_flag_reachability(variants)
        report["passed"] = True
        return report
    finally:
        evidence.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: python -m adventure_studio.scumm_walkbox_flags_probe UPSTREAM GENERATED OUTPUT")
    run(*(Path(arg) for arg in sys.argv[1:]))
