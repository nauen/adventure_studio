"""Read-only inventory of the native resources in an existing SCUMM v6 ZIP."""
from dataclasses import dataclass
from hashlib import file_digest, sha256
import json
from os import PathLike
from zipfile import BadZipFile, ZipFile

from .scumm_binary import Chunk, parse_chunks


_DIRECTORY = {"DSCR": "SCRP", "DCOS": "COST", "DCHR": "CHAR", "DSOU": "SOUN"}


@dataclass(frozen=True)
class ExportResource:
    room: int
    tag: str
    number: int
    in_room: bool
    data: bytes
    room_name: str | None = None
    offset: int | None = None

    @property
    def key(self) -> str:
        # Keep source labels for display, but let arbitrary chunk tags
        # neither become paths nor collide with their escaped spelling.
        tag = self.tag if self.tag.isalnum() else "_" + self.tag.encode("ascii").hex()
        parent = f"room-{self.room}" + ("/room" if self.in_room else "")
        return f"{parent}/{tag}-{self.number}"


@dataclass(frozen=True)
class ExportRoomBlock:
    room: int
    room_name: str | None
    data: bytes
    offset: int | None = None

    @property
    def filename(self):
        return f"tentacle-{self.room:03}.lflf"


@dataclass(frozen=True)
class ExportArchiveInventory:
    resources: tuple[ExportResource, ...]
    rooms: tuple[ExportRoomBlock, ...]
    report: bytes | None = None


def _decode(data):
    return bytes(byte ^ 0x69 for byte in data)


def _room_names(index: bytes, chunks: tuple[Chunk, ...]) -> dict[int, str]:
    sources = [chunk for chunk in chunks if chunk.tag == "RNAM"]
    if not sources:   # Foreign and older v6 packages can omit this directory.
        return {}
    if len(sources) != 1:
        raise ValueError("RNAM: doppeltes Raum-Namensverzeichnis.")
    block = sources[0]
    payload = index[block.offset + 8:block.end]
    if not payload or payload[-1] != 0 or (len(payload) - 1) % 10:
        raise ValueError("RNAM: ungültiges v6-Raum-Namensverzeichnis.")
    result = {}
    seen = set()
    for pos in range(0, len(payload) - 1, 10):
        number = payload[pos]
        if number == 0 or number in seen:
            raise ValueError("RNAM: doppelte oder ungültige Raum-ID.")
        seen.add(number)
        name = bytes(n ^ 0xFF for n in payload[pos + 1:pos + 10]).split(b"\0", 1)[0]
        if name and all(32 <= value < 127 for value in name):
            result[number] = name.decode("ascii")
    return result


def _regions(index: bytes, chunks: tuple[Chunk, ...]):
    entries = {}
    seen = set()
    for block in chunks:
        tag = _DIRECTORY.get(block.tag)
        if tag is None:
            continue
        if tag in seen:
            raise ValueError(f"{block.tag}: doppeltes Ressourcenverzeichnis.")
        seen.add(tag)
        items = index[block.offset + 8:block.end]
        count = int.from_bytes(items[:2], "little")
        if len(items) != 2 + 5 * count:
            raise ValueError(f"{block.tag}: ungültige Länge des Ressourcenverzeichnisses.")
        for number in range(count):
            if (room := items[2 + number]) == 0:
                continue
            pointer = 2 + count + number * 4
            offset = int.from_bytes(items[pointer:pointer + 4], "little")
            location = (tag, room, offset)
            if location in entries:
                raise ValueError(f"{tag} {number}: doppelte Adresse in Raum {room}.")
            entries[location] = number
    return entries


def _room_ids(binary: bytes, loff: Chunk):
    payload = binary[loff.offset + 8:loff.end]
    if not payload or len(payload) != 1 + 5 * payload[0]:
        raise ValueError("LOFF: ungültige Länge des Raumverzeichnisses.")
    by_offset = {}
    room_ids = set()
    for cursor in range(1, len(payload), 5):
        number = payload[cursor]
        offset = int.from_bytes(payload[cursor + 1:cursor + 5], "little")
        if number in room_ids or offset in by_offset or number == 0:
            raise ValueError(f"LOFF: ungültige oder doppelte Adresse für Raum {number}.")
        by_offset[offset] = number
        room_ids.add(number)
    return by_offset


def inspect_export(path: str | PathLike) -> tuple[ExportResource, ...]:
    """Inspect an archived v6 pair without extracting to disk or changing it."""
    return read_export_archive(path, include_room_blocks=False).resources


def read_export_archive(path: str | PathLike, *, include_room_blocks: bool = True,
                        include_report: bool = False) -> ExportArchiveInventory:
    """Return original resources and complete native LFLF blocks by LOFF ID."""
    try:
        with open(path, "rb") as source, ZipFile(source) as archive:
            members = {}
            wanted = ("tentacle.000", "tentacle.001")
            names = archive.namelist()
            contents = []
            for name in wanted:
                match = [entry for entry in names if entry.lower() == name]
                if len(match) != 1:
                    raise ValueError(f"{name}: muss einmal im Export-ZIP enthalten sein.")
                encoded = archive.read(match[0])
                contents.append(_decode(encoded))
                if include_report:
                    members[name] = {"size": len(encoded), "sha256": sha256(encoded).hexdigest()}
            archive_sha256 = None
            if include_report:
                source.seek(0)
                archive_sha256 = file_digest(source, "sha256").hexdigest()
    except BadZipFile as error:
        raise ValueError("Kein gültiges SCUMM-Export-ZIP.") from error
    index, binary = contents
    roots = parse_chunks(binary)
    if len(roots) != 1 or roots[0].tag != "LECF" or not roots[0].children:
        raise ValueError("tentacle.001: erwarteter SCUMM-v6-LECF-Block fehlt.")
    loff, *containers = roots[0].children
    if loff.tag != "LOFF":
        raise ValueError("tentacle.001: das LOFF-Raumverzeichnis fehlt.")
    room_ids = _room_ids(binary, loff)
    index_chunks = parse_chunks(index)
    labels = _room_names(index, index_chunks)
    directory = _regions(index, index_chunks)
    found = set()
    rows = []
    unindexed = []
    room_blocks = []
    for container in containers:
        if container.tag != "LFLF" or not container.children or container.children[0].tag != "ROOM":
            raise ValueError("tentacle.001: erwarteter LFLF-Raumblock fehlt.")
        room_block, *others = container.children
        room = room_ids.get(room_block.offset)
        if room is None:
            raise ValueError(f"LOFF: kein Raum für Position {room_block.offset}.")
        found.add(room_block.offset)
        # The standard export uses XOR 0x69 for .001. Reapply the same
        # key to the exact original block span, not regenerated children.
        if include_room_blocks or include_report:
            room_blocks.append(ExportRoomBlock(
                room, labels.get(room), _decode(binary[container.offset:container.end]), container.offset))
        for position, block in enumerate(room_block.children):
            rows.append(ExportResource(room, block.tag, position, True, binary[block.offset:block.end], labels.get(room), block.offset))
        for position, block in enumerate(others):
            if block.tag in _DIRECTORY.values():
                location = (block.tag, room, block.offset - room_block.offset)
                number = directory.pop(location, None)
                if number is None:
                    unindexed.append(f"{block.tag} in Raum {room} an Position {block.offset}")
                    continue
            else:
                number = position
            rows.append(ExportResource(room, block.tag, number, False, binary[block.offset:block.end], labels.get(room), block.offset))
    if directory:
        (tag, room, _), number = next(iter(directory.items()))
        raise ValueError(f"{tag} {number}: Adresse aus tentacle.000 zeigt nicht auf die Ressource in Raum {room}.")
    if unindexed:
        raise ValueError("Kein passender Eintrag in tentacle.000: " + unindexed[0] + ".")
    if found != room_ids.keys():
        raise ValueError("LOFF: mindestens eine eingetragene Raumadresse hat keinen Raumblock.")
    resources = tuple(sorted(rows, key=lambda row: (row.room, row.in_room, row.tag, row.number)))
    rooms = tuple(sorted(room_blocks, key=lambda row: row.room))
    report = None
    if include_report:
        report = _report_bytes(archive_sha256, members, rooms, resources)
    return ExportArchiveInventory(resources, rooms if include_room_blocks else (), report)


def _report_bytes(archive_sha256, members, rooms, resources):
    # All positions address the stored .001 file from byte zero. XOR changes
    # bytes, not offsets. Indices of unindexed chunks are not native IDs.
    contents = {
        "format_version": 1,
        "profile": "SCUMM v6 (Studio)",
        "scope": "package_structure",
        "archive_sha256": archive_sha256,
        "members": members,
        "offset_basis": "absolute byte offset in tentacle.001",
        "rooms": [{"id": row.room, "offset": row.offset, "size": len(row.data),
                   **({"name": row.room_name} if row.room_name else {})} for row in rooms],
        "resources": [
            {"key": row.key, "room": row.room, "tag": row.tag, "offset": row.offset,
             "size": len(row.data),
             **({"id": row.number} if not row.in_room and row.tag in _DIRECTORY.values()
                else {"position": row.number})}
            for row in resources
        ],
    }
    return (json.dumps(contents, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode("utf-8")
