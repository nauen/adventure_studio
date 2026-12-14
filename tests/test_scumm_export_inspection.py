"""Contract for inspecting an already linked Studio export without rebuilding."""
from collections import Counter
import os
from pathlib import Path
import tempfile
import unittest
import warnings
from zipfile import ZipFile

from adventure_studio.scumm_export_inspection import inspect_export

def chunk(tag, payload=b""):
    return tag.encode("ascii") + (8 + len(payload)).to_bytes(4, "big") + payload

def directory(tag, locations):
    return chunk(tag, len(locations).to_bytes(2, "little")
                 + bytes(room for room, _ in locations)
                 + b"".join(offset.to_bytes(4, "little") for _, offset in locations))

def encoded(data):
    return bytes(x ^ 0x69 for x in data)

def make_archive(path, fault=None):
    fill = chunk("TRNS", b"\x00\x00")
    room_data = chunk("ROOM", chunk("RMHD", b"\x40\x01\xc8\x00") + fill)
    script = chunk("SCRP", b"abc")
    sound = chunk("SOUN", chunk("MIDI", b"demo"))
    room = chunk("LFLF", room_data + script + sound)
    address = 30 # LECF 8 + LOFF 14 + LFLF 8
    linked = chunk("LECF", chunk("LOFF", b"\x01\x05" + address.to_bytes(4, "little")) + room)
    idx = (directory("DSCR", [(0, 0), (5, len(room_data) + (fault == "bad-offset"))])
           + directory("DSOU", [(0, 0), (5, len(room_data) + len(script))]))
    with ZipFile(path, "w") as archive:
        if fault != "no-index":
            archive.writestr("tentacle.000", encoded(idx))
        archive.writestr("tentacle.001", encoded(linked))
        if fault == "duplicate":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                archive.writestr("tentacle.001", encoded(linked))
    return room_data, script, sound

class NativeExportInspectionTest(unittest.TestCase):
    def test_select_indexed_payload_and_room_children_without_repacking(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "export.zip"
            room, script, sound = make_archive(path)
            before = path.read_bytes()
            rows = inspect_export(path)
            self.assertEqual(path.read_bytes(), before)
        observations = {item.key: item.data for item in rows}
        self.assertEqual(observations["room-5/SCRP-1"], script)
        self.assertEqual(observations["room-5/SOUN-1"], sound)
        self.assertEqual(observations["room-5/room/RMHD-0"], room[8:20])
        self.assertEqual(len(observations), len(rows))

    def test_missing_resource_members_and_nonmatching_index_are_diagnosed(self):
        with tempfile.TemporaryDirectory() as work:
            for fault, message in (("bad-offset", r"SCRP.*1"), ("no-index", r"tentacle\.000"),
                                   ("duplicate", r"tentacle\.001")):
                with self.subTest(fault=fault):
                    path = Path(work) / (fault + ".zip")
                    make_archive(path, fault)
                    with self.assertRaisesRegex(ValueError, message):
                        inspect_export(path)

    @unittest.skipUnless(os.environ.get("PROFESSOR_EXPORT"), "real Studio export not supplied")
    def test_real_professor_export_keeps_all_uncompressed_raw_resources(self):
        rows = inspect_export(Path(os.environ["PROFESSOR_EXPORT"]))
        self.assertEqual(len(rows), 144)
        self.assertEqual({row.room for row in rows}, {1, 2, 3, 4, 5})
        counts = Counter(row.tag for row in rows)
        self.assertEqual({x:counts[x] for x in ("SCRP","COST","CHAR","OBIM","OBCD")},
                         {"SCRP":24,"COST":5,"CHAR":3,"OBIM":28,"OBCD":28})

    @unittest.skipUnless(os.environ.get("STATION_EXPORT"), "Station control export not supplied")
    def test_station_retains_all_three_complete_indexed_sounds(self):
        rows = inspect_export(Path(os.environ["STATION_EXPORT"]))
        self.assertEqual(len(rows), 141)
        self.assertEqual([(r.room, r.number, len(r.data), r.data[:4]) for r in rows if r.tag == "SOUN"],
                         [(4, 1, 55175, b"SOUN"), (5, 2, 204, b"SOUN"), (5, 3, 55175, b"SOUN")])

class PackageReportTest(unittest.TestCase):
    def test_report_identifies_exact_archive_and_member_offsets_without_exporting_payloads(self):
        from hashlib import sha256
        import json
        from shutil import copyfile
        from adventure_studio.scumm_export_inspection import read_export_archive

        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "built.zip"
            uploaded = Path(work) / "uploaded.zip"
            make_archive(path)
            copyfile(path, uploaded)
            parsed = read_export_archive(path, include_report=True)
            data = parsed.report
            self.assertEqual(data, read_export_archive(uploaded, include_room_blocks=False,
                                                       include_report=True).report)
            info = json.loads(data)
            self.assertEqual(info["scope"], "package_structure")
            self.assertEqual(info["archive_sha256"], sha256(path.read_bytes()).hexdigest())
            self.assertNotIn(str(path), data.decode())
            with ZipFile(path) as z:
                binary = encoded(z.read("tentacle.001"))
                for name, metadata in info["members"].items():
                    member = z.read(name)
                    self.assertEqual(metadata, {"size": len(member), "sha256": sha256(member).hexdigest()})
            self.assertEqual(info["rooms"][0]["id"], 5)
            self.assertEqual(binary[info["rooms"][0]["offset"]:][:4], b"LFLF")
            for row in info["resources"]:
                self.assertEqual(binary[row["offset"]:][:4].decode(), row["tag"])
                self.assertTrue(("id" in row) ^ ("position" in row))
            self.assertTrue(all(not {"data", "payload"}.intersection(row) for row in info["resources"]))

    def test_incomplete_index_cannot_produce_a_report(self):
        from adventure_studio.scumm_export_inspection import read_export_archive
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "incomplete.zip"
            make_archive(path, "no-index")
            with self.assertRaisesRegex(ValueError, r"tentacle\.000"):
                read_export_archive(path, include_report=True)
