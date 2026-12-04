"""Contract-first, source-only trial for actor presence in the existing Station."""

ROOM = "Airlock"
ACTOR = "SpeakerRobot"
PRESENT = f"getActorRoom({ACTOR}) == VAR_ROOM"
ABSENT = f"getActorRoom({ACTOR}) != VAR_ROOM"

CASES = (
    ("WindowPanel", "Open", f"            putActorAt({ACTOR}, 224, 132, Airlock);\n"),
    ("WindowPanel", "Close", f"            putActorAt({ACTOR}, 288, 135, Service);\n"),
    ("HatchPanel", "Open",
     f"            if ({PRESENT}) setObjectState(WindowPanel, 2);\n"
     f"            if ({ABSENT}) setObjectState(WindowPanel, 1);\n"),
)


def trial(source):
    # The Actor's original room is not otherwise referenced by the Airlock.
    declaration = "room Service;\n" if "room Service;\n" not in source else ""
    edited = declaration + source
    changes = []
    for object_id, verb, operations in CASES:
        marker = f"    object {object_id} {{\n"
        assert edited.count(marker) == 1
        start = edited.index(marker)
        end = edited.find("\n    object ", start + len(marker))
        if end < 0:
            end = edited.index("\n    local script entry()", start)
        segment = edited[start:end]
        header = "        verb(int vrb, int objA, int objB) {\n"
        case = f"        case {verb}:\n"
        if segment.count(header) != 1 or case in segment:
            raise ValueError(f"{object_id} / {verb} must be unused in the original game")
        addition = case + operations + "            return;\n"
        changes.append(addition)
        edited = edited[:start] + segment.replace(header, header + addition, 1) + edited[end:]
    restored = edited
    for addition in changes:
        assert restored.count(addition) == 1
        restored = restored.replace(addition, "", 1)
    assert restored == declaration + source
    return edited
