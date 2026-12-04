"""Smaller diagnostic: the same Robot is present in Service and absent in Airlock."""
from pathlib import Path
import sys

from adventure_studio.studio_project import parse_studio_project
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_assets import scummc_room_source


ACTOR = "SpeakerRobot"
CASES = {
    "Service": {
        "StatusPanel": (
            "            if (getObjectState(StatusPanel) == 0) { setObjectState(StatusPanel, 1); return; }\n"
            f"            if (getActorRoom({ACTOR}) == VAR_ROOM) setObjectState(StatusPanel, 0);\n"
        ),
    },
    "Airlock": {
        "WindowPanel": "            setObjectState(WindowPanel, 2);\n",
        "HatchPanel": f"            if (getActorRoom({ACTOR}) != VAR_ROOM) setObjectState(WindowPanel, 1);\n",
    },
}


def trial(room_name, source):
    changed = source
    additions = []
    for object_id, commands in CASES[room_name].items():
        marker = f"    object {object_id} {{\n"
        assert changed.count(marker) == 1
        begin = changed.index(marker)
        end = changed.find("\n    object ", begin + len(marker))
        if end < 0:
            end = changed.index("\n    local script entry()", begin)
        segment = changed[begin:end]
        header = "        verb(int vrb, int objA, int objB) {\n"
        assert "case Pull:" not in segment and segment.count(header) == 1
        addition = "        case Pull:\n" + commands + "            return;\n"
        changed = changed[:begin] + segment.replace(header, header + addition, 1) + changed[end:]
        additions.append(addition)

    recovered = changed
    for addition in additions:
        assert recovered.count(addition) == 1
        recovered = recovered.replace(addition, "", 1)
    assert recovered == source
    return changed


def check(project):
    _, raw = parse_studio_project(project.read_text())
    document = parse_document(raw)
    assert next(item for item in document.actors if item.id == ACTOR).room == "Service"
    for room in document.rooms:
        if room.name not in CASES:
            continue
        verbs = {(item.hotspot_id, item.verb) for item in document.interaction_sequences if item.room == room.name}
        assert all((name, "Pull") not in verbs and (name, "Push") in verbs for name in CASES[room.name])
        built = trial(room.name, scummc_room_source(room))
        assert f"getActorRoom({ACTOR})" in built
    print("Both rooms have the expected actor and original free input bindings.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
