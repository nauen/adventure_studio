"""Queries on current physical room geometry, not an actor's assigned box."""

from dataclasses import dataclass, replace
from enum import StrEnum


class RoomBoxQueryKind(StrEnum):
    CONTAINS = "contains"
    FIND = "find"
    ATTRIBUTES = "attributes"


ROOM_BOX_ACTIONS = {
    "Raumpunkt in einem Laufbereich prüfen": RoomBoxQueryKind.CONTAINS,
    "Besonderen Laufbereich am Raumpunkt suchen": RoomBoxQueryKind.FIND,
    "Laufbereich-Eigenschaften als Spielwert speichern": RoomBoxQueryKind.ATTRIBUTES,
}


@dataclass(frozen=True)
class RoomBoxQuery:
    kind: RoomBoxQueryKind
    point: tuple[int, int] | None = None
    box: int | None = None

    def __post_init__(self):
        if not isinstance(self.kind, RoomBoxQueryKind):
            raise ValueError("Unbekannte Abfrage für den Laufbereich.")
        if self.kind is RoomBoxQueryKind.ATTRIBUTES:
            if self.point is not None:
                raise ValueError("Die Laufbereichs-Eigenschaften brauchen keinen Raumpunkt.")
        elif (not isinstance(self.point, tuple) or len(self.point) != 2 or any(
                type(value) is not int or not -32768 <= value <= 32767 for value in self.point)):
            raise ValueError("Der Raumpunkt braucht zwei darstellbare ganze Koordinaten.")
        if self.kind is RoomBoxQueryKind.FIND:
            if self.box is not None:
                raise ValueError("Die Suche wählt den Laufbereich im Spiel.")
        elif type(self.box) is not int or not 1 <= self.box < 255:
            # Editor numbering starts after the implicit BOXD dummy entry.
            # SCUMM uses 255 for an invalid walkbox.
            raise ValueError("Wähle einen angelegten Laufbereich im aktuellen Raum.")

    @classmethod
    def from_fields(cls, fields: dict) -> "RoomBoxQuery":
        if not isinstance(fields, dict) or "kind" not in fields or set(fields) - {"kind", "point", "box"}:
            raise ValueError("Ungültige gespeicherte Laufbereichsabfrage.")
        point = fields.get("point")
        if point is not None and not isinstance(point, list):
            raise ValueError("Ungültiger gespeicherter Raumpunkt.")
        return cls(RoomBoxQueryKind(fields["kind"]), tuple(point) if point is not None else None, fields.get("box"))

    def fields(self) -> dict:
        return {"kind": self.kind.value,
                **({"point": list(self.point)} if self.point is not None else {}),
                **({"box": self.box} if self.box is not None else {})}

    def after_box_removed(self, removed: int) -> "RoomBoxQuery":
        # Explicit references keep their polygon when an earlier row is removed.
        # An implicit search simply examines the newly saved room.
        if self.box is None or self.box < removed:
            return self
        if self.box == removed:
            raise ValueError(f"Laufbereich {removed} wird in einer Interaktion abgefragt.")
        return replace(self, box=self.box - 1)

    def scummc(self, box_count: int) -> str:
        if type(box_count) is not int or not 0 <= box_count < 255:
            raise ValueError("Ungültige Zahl angelegter Laufbereiche.")
        if self.box is not None and self.box > box_count:
            raise ValueError("Der gewählte Laufbereich gehört nicht zum aktuellen Raum.")
        if self.kind is RoomBoxQueryKind.ATTRIBUTES:
            return f"getBoxFlags({self.box})"
        x, y = self.point
        if self.kind is RoomBoxQueryKind.FIND:
            return f"getSpecialBox({x},{y})"
        return f"isInBox({x},{y},{self.box})"


@dataclass(frozen=True)
class SampleRoomBoxStep:
    name: str
    query: RoomBoxQuery
