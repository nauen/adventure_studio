"""Stock SCUMM v6: test rendered custom labels from the exact normal Studio export."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from zipfile import ZipFile

from PIL import Image, ImageChops
from adventure_studio.scumm_dialogue_probe import _capture, _click
from adventure_studio.scumm_language_runtime_probe import SCREEN_GUI_CLICK_Y


BOUND = (342, 568, 454, 584)
CONTROL = (492, 568, 552, 584)
TAIL = (406, 568, 454, 584)


def differing(before, after):
    return sum(max(pixel) >= 24 for pixel in ImageChops.difference(before, after).getdata())


def run(out):
    manifest = json.loads((out / 'browser-localized-action.json').read_text())
    archive = out / 'locale-1440.zip'
    assert sha256(archive.read_bytes()).hexdigest() == manifest['archive_sha256']
    assert sha256((out / 'locale-430.zip').read_bytes()).hexdigest() == manifest['archive_sha256']
    game, frames = (out / item for item in ('game', 'frames'))
    game.mkdir(exist_ok=True)
    frames.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name, digest in manifest['linked_sha256'].items():
            data = linked.read(name)
            assert sha256(data).hexdigest() == digest
            (game / name).write_bytes(data)
        if 'tentacle.sou' in linked.namelist():
            (game / 'tentacle.sou').write_bytes(linked.read('tentacle.sou'))
    trace = out / 'scummvm.log'
    args = ['scummvm', '--debuglevel=3', f'--path={game.resolve()}', f'--savepath={out.resolve()}',
            f'--config={(out / "native.ini").resolve()}', 'tentacle']

    def key(*args):
        subprocess.run(['xdotool', *args], check=True, timeout=5)

    def capture(name):
        _capture(frames, name)
        with Image.open(frames / f'scummvm-{name}.png') as frame:
            rgb = frame.convert('RGB')
            return tuple(rgb.crop(box) for box in (BOUND, CONTROL, TAIL))

    def wait(process, name, check):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline and process.poll() is None:
            images = capture(name)
            if check(images):
                return images
            time.sleep(.2)
        raise RuntimeError(f'No rendering evidence for {name}; ScummVM exit: {process.poll()}.')

    def ink(region):
        background = region.getpixel((region.width - 1, region.height - 1))
        return sum(max(abs(a - b) for a, b in zip(pixel, background)) >= 24
                   for pixel in region.getdata())

    def action_event(process, trigger):
        size = trace.stat().st_size
        trigger()
        deadline = time.monotonic() + 5
        observed = ""
        while time.monotonic() < deadline and process.poll() is None:
            with trace.open("rb") as log:
                log.seek(size)
                observed = log.read().decode(errors="replace")
            match = re.search(r"Area=1 cmd=(\d+) button=1", observed)
            if match:
                return int(match[1])
            time.sleep(.1)
        raise AssertionError(f"Native verb selection not observed: {observed[-1200:]}")

    def selection(process):
        check = action_event(process, lambda: _click(496, 574))
        scan_click = action_event(process, lambda: _click(346, 574))
        scan_key = action_event(process, lambda: key("key", "z"))
        assert check > 0 and scan_click > 0 and check != scan_click
        assert scan_click == scan_key, (scan_click, scan_key)
        key("mousemove", "10", "10")
        return {"control": check, "click": scan_click, "shortcut": scan_key}

    with trace.open('wb') as log:
        proc = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, 'SDL_AUDIODRIVER': 'dummy'})
        try:
            key('mousemove', '10', '10')
            en = wait(proc, 'en-initial', lambda i: ink(i[0]) >= 20 and ink(i[1]) >= 20)
            _click(215, SCREEN_GUI_CLICK_Y)
            key('mousemove', '10', '10')
            de = wait(proc, 'de-click', lambda i: differing(en[0], i[0]) >= 30)
            assert differing(en[2], de[2]) >= 10, 'Translated text must extend beyond the source label.'
            assert differing(en[1], de[1]) <= 4, 'Unbound control label changed.'
            key('key', '2')
            en_key = wait(proc, 'en-key', lambda i: differing(en[0], i[0]) <= 4)
            assert differing(en[1], en_key[1]) <= 4
            key('key', '1')
            de_key = wait(proc, 'de-key', lambda i: differing(de[0], i[0]) <= 4)
            assert differing(en[1], de_key[1]) <= 4
            selection_de = selection(proc)
            _click(267, SCREEN_GUI_CLICK_Y)
            key('mousemove', '10', '10')
            en_click = wait(proc, 'en-click', lambda i: differing(en[0], i[0]) <= 4)
            assert differing(en[1], en_click[1]) <= 4
            selection_en = selection(proc)
            assert selection_en == selection_de, (selection_en, selection_de)
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=8)
    (out / 'native-localized-action.json').write_text(json.dumps({
        **manifest, 'en_de_pixel_difference': differing(en[0], de[0]),
        'tail_pixel_difference': differing(en[2], de[2]),
        'unbound_pixel_difference': differing(en[1], de[1]),
        'both_selectors_passed': True, 'same_custom_action_input': selection_en,
    }, indent=2) + '\n')


if __name__ == '__main__':
    run(Path(sys.argv[1]))
