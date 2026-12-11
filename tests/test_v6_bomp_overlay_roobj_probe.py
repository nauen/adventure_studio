from hashlib import sha256
import json
import os
from pathlib import Path
from shutil import copyfile
from struct import pack
import subprocess
from tempfile import TemporaryDirectory
import time
import unittest
from zipfile import ZipFile

from adventure_studio.scumm_binary import _descendants, parse_chunks
from adventure_studio.scumm_export_inspection import inspect_export
from adventure_studio.scumm_screen_overlay import (
    _chunk, _payload, _room_objects, bomp_chunk, graft_room_image,
    prepare_screen_overlays, show_screen_overlay,
)


class BompOverlayRoomProbe(unittest.TestCase):
    def test_literal_packet_split_and_transparent_index(self):
        first = bytes(range(128))
        data = bomp_chunk(130, 1, first + b"\xff\x05")
        self.assertEqual(data[8:18], pack("<5H", 0, 130, 1, 0, 0))
        self.assertEqual(data[18:], pack("<H", 132) + b"\xfe" + first + b"\x02\xff\x05")

    def test_encoded_row_length_preserves_unsigned_native_limit(self):
        # Literal packets add one header byte per 128 pixels.
        self.assertEqual(bomp_chunk(65026, 1, bytes(65026))[18:20], b"\xff\xff")
        with self.assertRaisesRegex(ValueError, "16-bit byte length"):
            bomp_chunk(65027, 1, bytes(65027))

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


    def test_reserve_named_carriers_without_reassigning_regular_objects(self):
        def symbol(name, kind, rid, address=0xffff):
            name = name.encode("ascii")
            return b"E" + bytes([len(name)]) + name + pack("<BBHH", kind, 0, rid, address)

        def room(name, objects, *, explicit=()):
            gsym = _chunk("GSYM", symbol(name, 2, 1))
            exported = b"".join(symbol(obj, 9, rid, dict(explicit).get(obj, 0xffff))
                                for rid, obj in enumerate(objects, 1))
            rsym = _chunk("RSYM", pack("<H", 1) + exported)
            images = b"".join(
                _chunk("obim", _chunk("imhd", pack("<H", rid) + bytes(20))
                       + _chunk("IM01", _chunk("SMAP", b"unchanged")))
                for rid in range(1, len(objects) + 1)
            )
            return _chunk("room", b"\x06" + _chunk("STAB", gsym + rsym) + images)

        files = (room("Studio", ("Overlay", "Door", "Fixed"), explicit=(("Fixed", 30),)),
                 room("Road", ("Overlay", "Sign")))
        image = (2, 1, b"\xff\x05")
        result = prepare_screen_overlays(files, {("Studio", "Overlay"): image, ("Road", "Overlay"): image})
        original = {(s.room, s.name): (s.rid, s.address) for file in files for s in _room_objects(file)}
        updated = {(s.room, s.name): (s.rid, s.address) for file in result for s in _room_objects(file)}
        self.assertEqual(updated, {**original, ("Road", "Overlay"): (1, 31), ("Studio", "Overlay"): (1, 32)})
        self.assertTrue(all(bomp_chunk(*image) in file for file in result))
        self.assertIs(prepare_screen_overlays(files, {}), files)
        with self.assertRaisesRegex(ValueError, "generated screen overlay"):
            prepare_screen_overlays(files, {("Studio", "Missing"): image})

    def test_pinned_compiler_and_linker_relocate_the_generated_overlay(self):
        upstream = os.environ.get("ADVENTURE_STUDIO_SCUMMC")
        if not upstream:
            self.skipTest("Set ADVENTURE_STUDIO_SCUMMC to the pinned scc/sld directory")
        from PIL import Image

        directory = Path(upstream).resolve()
        # SCUMM v6 opens GUI charset 1 before the boot script runs.
        report_directory = os.environ.get("ADVENTURE_STUDIO_OVERLAY_PIXEL_PROBE")
        source = """int VAR_TIMER @46;
        room Overlay {
            image = "Room.bmp";
            /* GUI_CHARSET */
            object OverlayArt {
                x = 80; y = 64; w = 16; h = 16;
                name = "Overlay fixture";
                states = {{0, 0, "Art.bmp"}};
                state = 0;
            }
            object OrdinaryProp {
                x = 200; y = 64; w = 16; h = 16;
                name = "Ordinary prop";
                states = {{0, 0, "Art.bmp"}};
                state = 0;
            }
            script main(int bootParam) {
                int ASOverlayTicks;
                setScreen(0, 144);
                startRoom(Overlay);
                delaySeconds(2);
                /* TIMED_OVERLAY */
                delaySeconds(6);
                pauseGame();
            }
        }
        """
        overlay_marker = "                /* TIMED_OVERLAY */\n"
        plain_source = (source[:source.index("            object OverlayArt {")]
                        + source[source.index("            object OrdinaryProp {"):])
        plain_source = plain_source.replace(overlay_marker, "                delaySeconds(3);\n")
        source = source.replace(overlay_marker, show_screen_overlay("OverlayArt", 60, 44, 3, "                "))
        pixels = bytes(2 if x < y and not (4 <= x < 8 and 9 <= y < 13) else 255
                       for y in range(16) for x in range(16))
        with TemporaryDirectory() as work:
            folder = Path(work)
            for name, dimensions in (("Room", (320, 200)), ("Art", (16, 16))):
                image = Image.new("P", dimensions, 1)
                image.putpalette(bytes([0, 0, 0, 20, 90, 120, 222, 70, 80] + [0] * 759))
                image.save(folder / (name + ".bmp"))
            if report_directory:
                charset = Path(os.environ["ADVENTURE_STUDIO_OVERLAY_CHARSET"])
                copyfile(charset, folder / "Fixture.char")
                charset_declaration = 'chset Gui @1 = "Fixture.char";'
                source = source.replace("/* GUI_CHARSET */", charset_declaration)
                plain_source = plain_source.replace("/* GUI_CHARSET */", charset_declaration)
            for variant, program in (("Plain", plain_source), ("Generated", source)):
                (folder / f"{variant}.scc").write_text(program)
                subprocess.run([directory / "scc", "-V", "6", "-R", folder, "-o",
                                f"{variant}.roobj", f"{variant}.scc"],
                               cwd=folder, check=True, capture_output=True)
            generated = (folder / "Generated.roobj").read_bytes()
            grafted, = prepare_screen_overlays((generated,), {("Overlay", "OverlayArt"): (16, 16, pixels)})
            (folder / "Graft.roobj").write_bytes(grafted)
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
            changed_types = {"RMHD", "OBIM", "OBCD", "SCRP"}
            self.assertEqual([(x.room, x.tag, x.data) for x in baseline if x.tag not in changed_types],
                             [(x.room, x.tag, x.data) for x in grafted if x.tag not in changed_types])
            def object_images(resources):
                return [(x.data, tuple(_descendants(parse_chunks(x.data))))
                        for x in resources if x.tag == "OBIM"]

            baseline_images = object_images(baseline)
            grafted_images = object_images(grafted)
            obj_data, chunks = next((data, blocks) for data, blocks in grafted_images
                                    if any(part.tag == "BOMP" for part in blocks))
            ordinary, = (data for data, blocks in grafted_images
                         if not any(part.tag == "BOMP" for part in blocks))
            self.assertIn(ordinary, [data for data, _ in baseline_images])
            self.assertEqual(len(grafted_images), len(baseline_images) + 1)

            header, = (part for part in chunks if part.tag == "IMHD")
            self.assertEqual(int.from_bytes(_payload(obj_data, header)[:2], "little"), 30)
            bomp, = (part for part in chunks if part.tag == "BOMP")
            self.assertEqual(obj_data[bomp.offset:bomp.end], bomp_chunk(16, 16, pixels))
            if report_directory:
                observe_overlay(folder / "Graft", Path(report_directory), pixels)


def observe_overlay(game, evidence, pixels):
    """Diagnostic only: unchanged v6 draws and restores an exact transparent shape."""
    from PIL import ImageChops, ImageGrab

    display = os.environ["DISPLAY"]
    evidence.mkdir(parents=True, exist_ok=True)
    sounds = {**os.environ, "SDL_AUDIODRIVER": "dummy"}
    area = (312, 272, 344, 304)  # 2x at (60, 44) in the 1024x768 reference window.
    expected = [pixel != 255 for row in range(16) for _ in range(2)
                for pixel in pixels[row*16:(row+1)*16] for _ in range(2)]
    files = {f.name: sha256(f.read_bytes()).hexdigest() for f in game.glob("tentacle.00?")}
    for name in files:
        copyfile(game / name, evidence / name)
    with (evidence / "scummvm.log").open("w") as log:
        player = subprocess.Popen(
            ["scummvm", f"--path={game}", f"--savepath={evidence}",
             f"--config={evidence / 'scummvm.ini'}", "--music-driver=null", "tentacle"],
            env=sounds, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            def capture(name, condition):
                end = time.monotonic() + 14
                while time.monotonic() < end and player.poll() is None:
                    image = ImageGrab.grab(xdisplay=display).convert("RGB")
                    if condition(image.crop(area)):
                        image.save(evidence / f"{name}.png")
                        return image.crop(area)
                    time.sleep(.06)
                ImageGrab.grab(xdisplay=display).save(evidence / f"{name}-missing.png")
                raise AssertionError(f"Native overlay did not reach phase {name}")

            def color_close(a, b):
                return max(abs(x-y) for x,y in zip(a,b)) <= 10

            def contrast(patch):
                return [color_close(rgb, (222, 70, 80)) for rgb in patch.getdata()]

            before = capture("before", lambda f: all(color_close(rgb, (20, 90, 120)) for rgb in f.getdata()))
            during = capture("during", lambda f: contrast(f) == expected)
            visible_since = time.monotonic()
            assert all(pix == bg for pix, bg, opaque in zip(during.getdata(), before.getdata(), expected)
                       if not opaque)
            capture("after", lambda f: ImageChops.difference(f, before).getbbox() is None)
            elapsed = time.monotonic() - visible_since
            assert 2 <= elapsed <= 5, f"Unexpected 3-second overlay lifetime: {elapsed:.3f}s"
            (evidence / "overlay.json").write_text(json.dumps({
                "passed": True, "opaque_pixels": sum(expected), "transparent_pixels": expected.count(False),
                "restored_exactly": True, "visible_seconds": round(elapsed, 3), "linked_sha256": files,
            }, indent=2) + "\n")
        finally:
            if player.poll() is None:
                player.terminate()
                player.wait(timeout=10)
