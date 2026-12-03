"""Measure two BOXD blockers against the unchanged connected path in stock v6."""

from __future__ import annotations

import json
from pathlib import Path
import sys

from .scumm_assets import destination_fixture, scrolling_fixture
from .scumm_project import GameDocument, canonical_json, parse_document
from .scumm_room_visual_probe import black_costume_pixels, render_native_room
from .studio_sequences import author_room_box_connections, author_room_walkbox
from .studio_walkbox_lifecycle import author_room_walkbox_flag


def verify_flag_reachability(variants: dict) -> None:
    if set(variants) != {"open", "locked", "invisible", "cleared"}:
        raise ValueError("Both flags, the open baseline and the cleared control are required")
    intended = {"open": 0, "locked": 0x40, "invisible": 0x80, "cleared": 0}
    route = [[0, None, None], [None, 1, 2], [None, 1, 2]]
    for name, result in variants.items():
        expected_reached = name in ("open", "cleared")
        if result.get("flags") != intended[name] or result.get("routes") != route:
            raise RuntimeError(f"{name}: probe did not keep the same explicit BOXM and expected flag")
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
                                     allow_static_scene=name in ("locked", "invisible")),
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
