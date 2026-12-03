"""ScummC's uppercase route reads three distinct resource inputs."""
import unittest
from dataclasses import replace

from adventure_studio.scumm_boxedit_io import read_boxedit
from adventure_studio.scumm_boxedit_compiler import native_boxedit_compiler_files

from test_scumm_boxedit_io import block, NATIVE, NAMED, ROUTES, SCALES


class NativeCompilerFilesTests(unittest.TestCase):
    def test_separate_compiler_inputs_keep_reserved_entry_and_all_exact_bytes(self):
        matrix, scal = block(b"BOXM", b"\xff" + ROUTES), block(b"SCAL", SCALES)
        for data in (NATIVE + matrix + scal, NATIVE + scal + matrix):
            with self.subTest(data=data):
                resource = read_boxedit(data)
                result = native_boxedit_compiler_files(resource)
                self.assertEqual((result.boxd, result.boxm, result.scal), (NATIVE, matrix, scal))
                linked = read_boxedit(result.boxd + result.boxm + result.scal)
                self.assertEqual(linked.reserved_zero, resource.reserved_zero)
                self.assertEqual(linked.matrix, resource.matrix)
                self.assertEqual(linked.scale_bytes, resource.scale_bytes)

    def test_missing_blocks_or_inconsistent_matrix_are_not_silently_supplied(self):
        complete = read_boxedit(NATIVE + block(b"BOXM", ROUTES) + block(b"SCAL", SCALES))
        for value in (read_boxedit(NATIVE),
                      read_boxedit(NAMED + block(b"BOXM", ROUTES) + block(b"SCAL", SCALES)),
                      replace(complete, matrix=((0,),))):
            with self.subTest(value=value), self.assertRaises(ValueError):
                native_boxedit_compiler_files(value)
