"""A vertical strip repair changes only encoding, not any authored art."""
from struct import pack
from unittest import TestCase
from adventure_studio.scumm_binary import parse_chunks
from adventure_studio.scumm_room_bitmap import decode_room_strips
from adventure_studio.scumm_room_strip_export import fix_compiled_room_strips, horizontal_room_strips, _horizontal_strip

def chunk(tag, payload):
    return tag.encode("ascii")+pack(">I",8+len(payload))+payload

def smap(*strips):
    pos=8+4*len(strips)
    offsets=[]
    for data in strips:
        offsets.append(pack("<I",pos));pos+=len(data)
    return chunk("SMAP",b"".join(offsets)+b"".join(strips))

class RoomStripExportTest(TestCase):
    def test_repair_only_vertical_strips_from_exact_authored_pixels_before_link(self):
        # Distinguishable values across each row and column, including >127.
        height=4;width=16
        left=bytes((row*43+x*19)%256 for row in range(height) for x in range(8))
        right=bytes((row*71+x*23+19)%256 for row in range(height) for x in range(8))
        pixels=b"".join(left[y*8:y*8+8]+right[y*8:y*8+8] for y in range(height))
        horizontal=_horizontal_strip(right)
        # Simulate the compiler choosing opaque vertical code 18.
        vertical=bytes((18,19,0,0,0,0,0,0))
        original=smap(vertical,horizontal)
        corrected=horizontal_room_strips(original,width,height,pixels)
        assert corrected!=original
        self.assertEqual(decode_room_strips(corrected,width,height),pixels)
        second=int.from_bytes(corrected[12:16],"little")
        self.assertEqual(corrected[second:],horizontal)
        self.assertEqual(horizontal_room_strips(corrected,width,height,pixels),corrected)
        zplane=chunk("ZP01",b"mask-bytes")
        room=chunk("room",b"\x06"+chunk("RMHD",b"data")+chunk("RMIM",chunk("RMIH",b"head")+chunk("IM00",original+zplane))+chunk("CYCL",b"\0"))
        fixed=fix_compiled_room_strips(room,width,height,pixels)
        self.assertEqual(fixed,chunk("room",b"\x06"+chunk("RMHD",b"data")+chunk("RMIM",chunk("RMIH",b"head")+chunk("IM00",corrected+zplane))+chunk("CYCL",b"\0")))
        im=parse_chunks(fixed[9:])[1].find("IM00")[0]
        self.assertEqual(im.find("SMAP")[0].size,len(corrected))
