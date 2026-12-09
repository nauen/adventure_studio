"""One shared classic v6 query for objects loaded in the current room."""
import re

ROOM_OBJECT_MEMBERSHIP_KIND = "room-object-loaded"
ROOM_OBJECT_MEMBERSHIP = "ASRoomObjectLoaded"


def room_object_membership_expression(symbol, loaded):
    if (not isinstance(symbol, str)
            or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:::[A-Za-z][A-Za-z0-9_]*)?", symbol)
            or type(loaded) is not bool):
        raise ValueError("Eine Raumprüfung braucht ein benanntes, gültig verknüpftes Objekt.")
    return f"{'' if loaded else '!'}ResRoom::{ROOM_OBJECT_MEMBERSHIP}({symbol})"


def install_room_object_membership(source, header):
    entries = tuple(re.finditer(r"^    script main[ \t]*\(", source, re.M))
    if len(entries) != 1 or ROOM_OBJECT_MEMBERSHIP in source or ROOM_OBJECT_MEMBERSHIP in header:
        raise ValueError("Die native Startvorlage für die Raumobjekt-Abfrage fehlt.")
    # ScummC lowers value-returning scripts to writing variable 254. Declaring
    # the native slot makes even an otherwise tiny project link enough globals.
    declarations = "int ASRoomMembershipReturnSlot @254;\n"
    routine = f"""    script {ROOM_OBJECT_MEMBERSHIP}(int objectId) {{
        int *actualObjects;
        int previousKey, slot, found;
        previousKey = VAR_KEYPRESS;
        actualObjects = getRoomObjects(VAR_ROOM);
        found = 0;
        for (slot = 1; slot < actualObjects[0] && !found; slot++) {{
            if (actualObjects[slot] == objectId) {{
                found = 1;
            }}
        }}
        undim(actualObjects);
        VAR_KEYPRESS = previousKey;
        return found;
    }}

"""
    position = entries[0].start()
    return (declarations + source[:position] + routine + source[position:],
            header + f"\nscript ResRoom::{ROOM_OBJECT_MEMBERSHIP};\n")
