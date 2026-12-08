"""Probe what upstream rd extracts from an already exported SCUMM v6 ZIP.

Proof harness, not a feature or a replacement for playing the export.
"""
from argparse import ArgumentParser
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from adventure_studio.scumm_binary import parse_chunks


INDEX_TYPES = {"DSCR": "SCRP", "DCOS": "COST", "DCHR": "CHAR", "DSOU": "SOUN"}


def decoded(data):
    return bytes(x ^ 0x69 for x in data)


def room_offsets(binary, loff):
    payload = binary[loff.offset + 8:loff.end]
    assert len(payload) == 1 + 5 * payload[0]
    return {entry[0]: int.from_bytes(entry[1:], "little")
            for pos in range(1, len(payload), 5) if (entry := payload[pos:pos + 5])}


def resource_indices(index):
    ids = {}
    for chunk in parse_chunks(index):
        if chunk.tag not in INDEX_TYPES:
            continue
        payload = index[chunk.offset + 8:chunk.end]
        count = int.from_bytes(payload[:2], "little")
        assert len(payload) == 2 + count * 5
        for num in range(count):
            room = payload[2 + num]
            if room:
                address = 2 + count + num * 4
                ids[INDEX_TYPES[chunk.tag], room, int.from_bytes(payload[address:address + 4], "little")] = num
    return ids


def expected_exports(index, binary):
    lecf, = parse_chunks(binary)
    assert lecf.tag == "LECF"
    loff, *containers = lecf.children
    assert loff.tag == "LOFF"
    room_numbers = {offset: room for room, offset in room_offsets(binary, loff).items()}
    ids = resource_indices(index)
    expected, audio = {}, {}
    for container in containers:
        assert container.tag == "LFLF"
        room_chunk, *root = container.children
        assert room_chunk.tag == "ROOM"
        room = room_numbers[room_chunk.offset]
        folder = f"lfl.{room:03d}"
        for i, sub in enumerate(room_chunk.children):
            expected[f"{folder}/room/{sub.tag}.{i:03d}"] = binary[sub.offset:sub.end]
        for sub in root:
            if sub.tag not in INDEX_TYPES.values():
                continue
            id_ = ids[sub.tag, room, sub.offset - room_chunk.offset]
            if sub.tag == "SOUN":
                audio[room, id_] = sub
                continue
            expected[f"{folder}/{sub.tag}.{id_:03d}"] = binary[sub.offset:sub.end]
    return room_numbers, expected, audio


def probe(archive, rd):
    with ZipFile(archive) as project:
        raw_index, raw_binary = (project.read(f"tentacle.{n}") for n in ("000", "001"))
    index, binary = map(decoded, (raw_index, raw_binary))
    room_numbers, expected, audio = expected_exports(index, binary)
    with TemporaryDirectory() as work:
        folder = Path(work)
        for name, payload in (("TENTACLE.000", raw_index), ("TENTACLE.001", raw_binary)):
            (folder / name).write_bytes(payload)
        completed = subprocess.run([str(rd.resolve())], cwd=folder, capture_output=True, check=True, timeout=30)
        dump = folder / "dump"
        existing = {p.relative_to(dump).as_posix(): p for p in dump.rglob("*") if p.is_file()}
        for name, data in expected.items():
            assert name in existing, name
            assert existing.pop(name).read_bytes() == data, name

        # SOUN is a separate upstream code path. Do not copy rd's handling of
        # inner blocks until their wrapper, lengths and output format agree.
        return {
            "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
            "binary_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in (
                ("tentacle.000", raw_index), ("tentacle.001", raw_binary))},
            "rooms": sorted(room_numbers.values()),
            "byte_equal_by_type": dict(sorted(Counter(Path(k).name[:4] for k in expected).items())),
            "byte_equal_total": len(expected),
            "indexed_sounds": [{"room": r, "id": i, "size": x.size} for (r, i), x in sorted(audio.items())],
            "additional_rd_output": {name: p.stat().st_size for name, p in sorted(existing.items())},
            "rd_dump_warnings": [line.decode(errors="replace") for line in completed.stdout.splitlines()
                                 if b"Dump failed" in line or b"Failed to find object index" in line],
        }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("rd", type=Path)
    args = parser.parse_args()
    print(json.dumps(probe(args.archive, args.rd), ensure_ascii=False, indent=2))
