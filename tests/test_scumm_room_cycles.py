from struct import pack
import unittest

from adventure_studio.palette_animation import PaletteCycle
from adventure_studio.scumm_room_cycles import cycle_free_compiler_source, install_room_cycles


def chunk(tag, data):
    return tag + pack(">I", len(data) + 8) + data


def room(records=b"\0"):
    return chunk(b"room", bytes((6,)) + chunk(b"RMHD", bytes(6)) +
                 chunk(b"CYCL", records) + chunk(b"TRNS", bytes(2)))


class RoomCycleBinaryTest(unittest.TestCase):
    def test_writes_explicit_room_local_ids_and_keeps_other_chunks(self):
        cycles = (PaletteCycle("Water", 18, 21, 8), PaletteCycle("Lamp", 27, 29, 11, True))
        expected = (bytes.fromhex("01 00 00 08 00 00 00 12 15") +
                    pack(">BHHHBB", 2, 0, 16384//11, 2, 27, 29) + bytes(1))
        self.assertEqual(install_room_cycles(room(), cycles), room(expected))

    def test_no_cycle_changes_no_bytes_and_uses_all_sixteen_slots(self):
        self.assertEqual(install_room_cycles(room(), ()), room())
        cycles = tuple(PaletteCycle(f"N{i}", 2*i+1, 2*i+2, 4) for i in range(16))
        actual = install_room_cycles(room(), cycles)
        offset = actual.index(b"CYCL") + 8
        self.assertEqual([actual[offset+9*i] for i in range(16)], list(range(1, 17)))

    def test_compiler_input_excludes_only_its_generated_declarations(self):
        cycles = (PaletteCycle("Water", 18, 21, 8),)
        actual = cycle_free_compiler_source("room Harbor {\n    cycle Water = {8,0,18,21};\n}\n", cycles)
        self.assertEqual(actual, "room Harbor {\n}\n")
        with self.assertRaisesRegex(ValueError, "generated cycle"):
            cycle_free_compiler_source(actual, cycles)
        with self.assertRaisesRegex(ValueError, "empty"):
            install_room_cycles(room(b"\1\0"), cycles)
