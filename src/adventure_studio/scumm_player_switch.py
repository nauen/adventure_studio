"""Use the v6 active actor and stock per-actor inventory."""
from dataclasses import dataclass
import re


SWITCH_PLAYER_KIND = "Spielfigur wechseln"
ORIGINAL_PLAYER = "hero"
SWITCH_ARRIVAL = "ASPlayerSwitchArrival"
INVENTORY_ACTOR = "ASInventoryActor"


@dataclass(frozen=True)
class SwitchPlayerStep:
    actor_id: str

    def __post_init__(self):
        if not isinstance(self.actor_id, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", self.actor_id):
            raise ValueError("Bitte eine Spielfigur des Projekts wählen.")

    def scummc(self, indent):
        actor = self.actor_id
        return (f"{indent}if (getActorRoom({actor}) != 0 && VAR_EGO != {actor}) {{\n"
                f"{indent}    {SWITCH_ARRIVAL} = getActorRoom({actor}) != VAR_ROOM;\n"
                f"{indent}    VAR_EGO = {actor};\n"
                f"{indent}    setCurrentActor(VAR_EGO);\n"
                f"{indent}    cameraFollowActor(VAR_EGO);\n"
                f"{indent}}}\n")


def switchable_inventory(source, header):
    """Retarget the shipped GUI only in games that actually switch control."""
    if any(symbol in where for symbol in (SWITCH_ARRIVAL, INVENTORY_ACTOR) for where in (source, header)):
        raise ValueError("Die native Spielervorlage kollidiert mit dem Figurenwechsel.")
    if "getInventoryCount(hero)" not in source or "findInventory(hero," not in source:
        raise ValueError("Die Inventarvorlage für den Figurenwechsel ist nicht verfügbar.")
    source = source.replace("getInventoryCount(hero)", "getInventoryCount(VAR_EGO)")
    source = source.replace("findInventory(hero,", "findInventory(VAR_EGO,")
    if "int inventoryPage;" in source:
        marker = "    script inventoryHandler(int obj) {\n        int i, count;\n"
        if source.count(marker) != 1:
            raise ValueError("Die Inventarseite kann beim Figurenwechsel nicht neu geladen werden.")
        source = source.replace(marker, marker +
            f"        if ({INVENTORY_ACTOR} != VAR_EGO) {{ inventoryPage = 0; {INVENTORY_ACTOR} = VAR_EGO; }}\n")
        header += f"\nint {INVENTORY_ACTOR};\n"
    return source, header + f"\nint {SWITCH_ARRIVAL};\n"


def preserve_switch_arrival(source):
    """The selected actor is already at its authored position in the new room."""
    first = ("    local script entry() {\n        setCurrentActor(VAR_EGO);\n")
    if source.count(first) != 1:
        raise ValueError("Der native Raumeingang für den Figurenwechsel fehlt.")
    entry = source.index(first) + len(first)
    before, _, after = source[entry:].partition("        setActorStanding();\n")
    if not after or "putActorAt(VAR_EGO," not in before:
        raise ValueError("Die native Platzierung beim Figurenwechsel fehlt.")
    # Keep room-start handlers and drawing. Only the standard placement is
    # inappropriate when entering through a character already in that room.
    box_mode, placement = before.split("\n", 1)
    wrapped = "".join("    " + line for line in placement.splitlines(keepends=True))
    return (source[:entry] + box_mode + "\n" +
            f"        if ({SWITCH_ARRIVAL}) {{ {SWITCH_ARRIVAL} = 0; }} else {{\n"
            + wrapped + "        }\n        setActorStanding();\n" + after)
