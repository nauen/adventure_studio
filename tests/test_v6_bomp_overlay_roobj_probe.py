import os
from pathlib import Path
from struct import pack
import subprocess
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from adventure_studio.scumm_binary import _descendants, parse_chunks
from adventure_studio.scumm_export_inspection import inspect_export
from prepare_v6_bomp_overlay_roobj import _chunk, _payload, bomp_chunk, graft_room_image


class BompOverlayRoomProbe(unittest.TestCase):
    def test_literal_packet_split_and_transparent_index(self):
        first = bytes(range(128))
        data = bomp_chunk(130, 1, first + b"\xff\x05")
        self.assertEqual(data[8:18], pack("<5H", 0, 130, 1, 0, 0))
        self.assertEqual(data[18:], pack("<H", 132) + b"\xfe" + first + b"\x02\xff\x05")

    def test_prelink_patch_only_inserts_one_image_sibling_and_keeps_other_chunks(self):
        def obj(rid):
            return _chunk("obim", _chunk("imhd", pack("<H", rid) + bytes(20))
                          + _chunk("IM01", _chunk("SMAP", b"unchanged")))
        neighbor = obj(3)
        info = _chunk("STAB", b"unchanged symbols")
        before = _chunk("room", b"\x06" + info + obj(7) + neighbor)
        after = graft_room_image(before, 7, 2, 1, b"\xff\x05")
        root, = parse_chunks(after)
        body = _payload(after, root)[1:]
        names, target, sibling = parse_chunks(body)
        self.assertEqual(body[names.offset:names.end], info)
        self.assertEqual(body[sibling.offset:sibling.end], neighbor)
        _, art = parse_chunks(_payload(body, target))
        smap, overlay = art.children
        self.assertEqual(smap.tag, "SMAP")
        self.assertEqual(overlay.tag, "BOMP")
        self.assertEqual(art.size, 8 + smap.size + overlay.size)
        with self.assertRaisesRegex(ValueError, "matching"):
            graft_room_image(before, 10, 2, 1, b"\xff\x05")
        with self.assertRaisesRegex(ValueError, "unmodified"):
            graft_room_image(after, 7, 2, 1, b"\xff\x05")


    def test_pinned_compiler_and_linker_preserve_the_graft_and_rebuild_directory(self):
        upstream = os.environ.get("ADVENTURE_STUDIO_SCUMMC")
        if not upstream:
            self.skipTest("Set ADVENTURE_STUDIO_SCUMMC to the pinned scc/sld directory")
        from PIL import Image

        directory = Path(upstream).resolve()
        source = """room Overlay {
            image = "Room.bmp";
            object OverlayArt @40 {
                x = 80; y = 64; w = 16; h = 16;
                name = "Overlay fixture";
                states = {{0, 0, "Art.bmp"}};
                state = 0;
            }
            script main(int bootParam) {
                int frame;
                startRoom(Overlay);
                for (frame = 0; frame < 60; frame++) {
                    enqueueObject(OverlayArt, 60, 44, 0, 0, 255, 255, 1);
                    breakScript();
                }
                pauseGame();
            }
        }
        """
        pixels = bytes(2 if x < y and not (4 <= x < 8 and 9 <= y < 13) else 255
                       for y in range(16) for x in range(16))
        with TemporaryDirectory() as work:
            folder = Path(work)
            for name, dimensions in (("Room", (320, 200)), ("Art", (16, 16))):
                image = Image.new("P", dimensions, 1)
                image.putpalette(bytes([0, 0, 0, 20, 90, 120, 222, 70, 80] + [0] * 759))
                image.save(folder / (name + ".bmp"))
            (folder / "Overlay.scc").write_text(source)
            subprocess.run([directory / "scc", "-V", "6", "-R", folder, "-o", "Plain.roobj", "Overlay.scc"],
                           cwd=folder, check=True, capture_output=True)
            plain = (folder / "Plain.roobj").read_bytes()
            root, = parse_chunks(plain)
            body = _payload(plain, root)[1:]
            art, = (c for c in parse_chunks(body) if c.tag == "obim")
            obj = _payload(body, art)
            meta = parse_chunks(obj)[0]
            rid = int.from_bytes(_payload(obj, meta)[:2], "little")
            (folder / "Graft.roobj").write_bytes(graft_room_image(plain, rid, 16, 16, pixels))
            exports = {}
            for variant in ("Plain", "Graft"):
                game = folder / variant
                game.mkdir()
                subprocess.run([directory / "sld", "-o", game / "tentacle", "-key", "0x69", variant + ".roobj"],
                               cwd=folder, check=True, capture_output=True)
                archive = game / "game.zip"
                with ZipFile(archive, "w") as bundle:
                    for name in ("tentacle.000", "tentacle.001"):
                        bundle.write(game / name, name)
                exports[variant] = inspect_export(archive)
            baseline = exports["Plain"]
            grafted = exports["Graft"]
            self.assertEqual([(x.room, x.tag, x.number) for x in baseline],
                             [(x.room, x.tag, x.number) for x in grafted])
            self.assertEqual([x.data for x in baseline if x.tag != "OBIM"],
                             [x.data for x in grafted if x.tag != "OBIM"])
            obj_data, = (x.data for x in grafted if x.tag == "OBIM")
            chunks = tuple(_descendants(parse_chunks(obj_data)))
            header, = (part for part in chunks if part.tag == "IMHD")
            self.assertEqual(int.from_bytes(_payload(obj_data, header)[:2], "little"), 40)
            bomp, = (part for part in chunks if part.tag == "BOMP")
            self.assertEqual(obj_data[bomp.offset:bomp.end], bomp_chunk(16, 16, pixels))
