"""The limited fixture decoder checks raw order and native LSB color runs."""

import unittest
from opaque_object_smap_probe import read_opaque_strip


class OpaqueObjectStripProbeTest(unittest.TestCase):
    def test_constant_and_raw_strips_are_row_major(self):
        self.assertEqual(read_opaque_strip(bytes((14,6,0,0)),2),bytes((6,))*16)
        raw=bytes(range(16))
        self.assertEqual(read_opaque_strip(bytes((1,))+raw,2),raw)

    def test_direction_and_absolute_color_differ_by_scan_order(self):
        # LSB flags: delta -1 (110), flipped delta +1 (111), absolute 12
        # (10 + 0011). The fourteen remaining values remain unchanged.
        bits=(1,1,0,1,1,1,1,0,0,0,1,1)
        stream=sum(b<<i for i,b in enumerate(bits)).to_bytes(4,"little")
        h=read_opaque_strip(bytes((24,6))+stream,2)
        v=read_opaque_strip(bytes((14,6))+stream,2)
        self.assertEqual(h[:4],bytes((6,5,6,12)))
        self.assertEqual((v[0],v[8],v[1],v[9]),(6,5,6,12))
        with self.assertRaisesRegex(ValueError,"not an opaque"):
            read_opaque_strip(bytes((34,6,0,0)),2)
