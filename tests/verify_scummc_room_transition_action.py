"""Compile the authored v6 room-effect pair with the real ScummC toolchain."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_toolchain import compile_story_game

from test_scumm_room_transitions import AuthoredRoomTransitionTests


def run(upstream: Path, output: Path) -> dict:
    src = output / "build"
    resources = src / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    raw = AuthoredRoomTransitionTests().make_source(first=(128, 129), second=(1, 134))
    (src / "project.json").write_text(raw, encoding="utf-8")
    export_document(parse_document(raw), resources)
    game = compile_story_game(src, upstream, output / "game")
    hashes = {name: sha256((game / name).read_bytes()).hexdigest()
              for name in ("tentacle.000", "tentacle.001")}
    linked = bytes(byte ^ 0x69 for byte in (game / "tentacle.001").read_bytes())
    # Stock v6 pushWord (0x01), low/high operands, roomOps (0x9c)
    # sub-op SO_ROOM_FADE (0xb5) (ScummC screenEffect).
    expected = {"0x8180": bytes.fromhex("01 80 81 9c b5"),
                "0x8601": bytes.fromhex("01 01 86 9c b5")}
    occurrences = {name: linked.count(data) for name, data in expected.items()}
    if occurrences != {"0x8180": 1, "0x8601": 2}:
        raise AssertionError(f"Native effect opcodes do not match ordinary and override paths: {occurrences}")
    result = {"passed": True, "opcodes": occurrences, "linked_sha256": hashes}
    (output / "native-room-transition-compiler.json").write_text(json.dumps(result, indent=2) + "\n",
                                                                  encoding="utf-8")
    return result


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
