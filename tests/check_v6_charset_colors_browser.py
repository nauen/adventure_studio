"""Author a colored Station 7 notice in Chrome and inspect the same linked ZIP in stock ScummVM."""
import json
import os
from pathlib import Path
import re
from dataclasses import replace
from hashlib import sha256
from struct import pack
import subprocess
import sys
import time
from tempfile import TemporaryDirectory

from PIL import ImageChops, ImageGrab
from adventure_studio.scumm_charset_switch import TEXT_CHARSET_COLORS_KIND, TEXT_CHARSET_LABELS
from adventure_studio.scumm_native_charset import parse_scummc_charset
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_room_notice import ROOM_NOTICE_KIND
from adventure_studio.scumm_station_probe import PANELS, run as station
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, replace_sequence_step, sequence_steps
from check_v6_charset_selection import AREA, PANEL, ROOM
from check_v6_named_native_inspection import extract
from examples.build_station import EXAMPLE, author_project
from replay_station_cue_capture import VERBS

MODES = (("Open", 0), ("LookAt", 1), ("Close", 0), ("Pull", 1))
MESSAGE = "WWWWWW"


def make_charset(output):
    # Three opaque ink slots in a synthetic 12×12 W; space is transparent.
    pixels = []
    for y in range(12):
        for x in range(12):
            if (x + y // 2) in (3, 10, 12, 19):
                pixels.append(2 if y < 8 else 3)
            elif x in (0, 11) and y < 8:
                pixels.append(1)
            else:
                pixels.append(0)
    packed = bytes(sum(pixels[i + n] << (6 - n * 2) for n in range(4))
                   for i in range(0, len(pixels), 4))
    blank = bytes((4, 12, 0, 0)) + bytes(12)
    mark = bytes((12, 12, 0, 0)) + packed
    # Cover printable ASCII for the normal font validator. Only the six W
    # glyphs are used in the test notice; no original game art is included.
    count = 127
    first = 4 + 4 * count
    font = pack("<BBH", 2, 12, count)
    font += b"".join(pack("<I", 0 if i < 32 else first if i == 32 else first + len(blank))
                     for i in range(count)) + blank + mark
    payload = pack("<IH", len(font) + 6, 0x0363) + bytes(range(1, 16)) + font
    data = b"CHAR" + pack(">I", 8 + len(payload)) + payload
    probe = parse_scummc_charset(data)
    assert set(probe.glyphs[ord("W")].pixels) == {0, 1, 2, 3}
    path = output / "two-color-w.char"
    path.write_bytes(data)
    return path


def project(output):
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    palette = next(room.palette for room in parse_document(raw).rooms if room.name == ROOM)
    def distance(left, right):
        return sum(abs(a - b) for a, b in zip(left, right))
    # Pick three distant saturated colors from the actual fixture palette.
    candidates = [i for i, rgb in enumerate(palette) if max(rgb) - min(rgb) >= 100]
    indices = sorted(set(candidates), key=lambda i: (-max(palette[i]), i))
    selected = []
    for index in indices:
        if all(distance(palette[prior], palette[index]) >= 130 for prior in selected):
            selected.append(index)
            if len(selected) == 3:
                break
    assert len(selected) == 3, (selected, palette)
    maps = []
    for changed in selected[:2]:
        inks = list(range(16))
        inks[2:4] = [changed, selected[2]]
        maps.append(", ".join(map(str, inks)))
    for verb, _ in MODES:
        for kind, subtitle in ((TEXT_CHARSET_LABELS["alternate"], ""),
                               ("Warten", ""), (ROOM_NOTICE_KIND, MESSAGE)):
            raw = append_sequence_step(raw, ROOM, PANEL, verb, kind,
                                       None, None, None, 1, 110, 60, subtitle=subtitle)
    expected = raw
    for verb, variant in MODES:
        expected = replace_sequence_step(expected, f"{ROOM}|{PANEL}|{verb}", 1,
                                         TEXT_CHARSET_COLORS_KIND, None, None, None, None, subtitle=maps[variant])
    seed = output / "seed.studio.json"
    seed.write_text(canonical_studio_project(story, raw))
    (output / "palette.json").write_text(json.dumps({
        "indices": selected, "rgb": [palette[index] for index in selected], "maps": maps,
    }))
    return story, raw, expected, seed, maps


def browser(output):
    from playwright.sync_api import expect, sync_playwright
    from gradio_browser_v6_costume_preload import download, open_project, select
    from gradio_browser_v6_script_cache import choose_action

    output.mkdir(parents=True, exist_ok=True)
    upload = make_charset(output)
    story, raw, expected, seed, maps = project(output)
    with sync_playwright() as pw:
        app = pw.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox"])
        expect.set_options(timeout=60000)
        for width in (1440, 430):
            saved = output / f"game-{width}.studio.json"
            for reopened in (False, True):
                page = app.new_page(viewport={"width": width, "height": 900}, accept_downloads=True)
                page.set_default_timeout(60000)
                for host in ("fonts.googleapis.com", "fonts.gstatic.com"):
                    page.route(f"https://{host}/**", lambda route: route.abort())
                try:
                    open_project(page, saved if reopened else seed, width == 430)
                    if not reopened:
                        page.get_by_text("Eigene SCUMM-Schrift prüfen (.char)", exact=True).click()
                        page.locator("#native-char-source input[type=file]").set_input_files(str(upload))
                        page.locator("#native-char-alternate-apply").click()
                        expect(page.locator("#native-char-alternate textarea")).to_have_value(
                            re.compile(sha256(upload.read_bytes()).hexdigest()[:12]))
                    select(page, "native-hotspot", PANEL)
                    for verb, variant in MODES:
                        identity = f"{ROOM}|{PANEL}|{verb}"
                        select(page, "native-condition-sequence", f"{ROOM} / {PANEL} / {verb} [sonst/immer]")
                        loaded = page.locator("#native-action-step-selection textarea, #native-action-step-selection input")
                        label = f"{ROOM} / {PANEL} / {verb}"
                        expect(loaded).to_have_value(f"{label} / Schritt 1")
                        wrapper = page.locator("#native-action-subtitle")
                        field = wrapper.locator("textarea")
                        if not reopened:
                            select(page, "native-action-step-pick", f"2. {sequence_steps(raw, identity)[1]}")
                            expect(loaded).to_have_value(f"{label} / Schritt 2")
                            choose_action(page, TEXT_CHARSET_COLORS_KIND)
                            expect(wrapper.get_by_text("Raumfarben für Schriftfarbplätze 0 bis 15", exact=True)).to_be_visible()
                            field.fill(maps[variant])
                            page.locator("#native-action-replace").click()
                            expect(page.locator("#native-action-steps textarea")).to_have_value(
                                re.compile(re.escape(TEXT_CHARSET_COLORS_KIND)))
                        else:
                            select(page, "native-action-step-pick", f"2. {sequence_steps(expected, identity)[1]}")
                            expect(loaded).to_have_value(f"{label} / Schritt 2")
                            expect(wrapper.get_by_text("Raumfarben für Schriftfarbplätze 0 bis 15", exact=True)).to_be_visible()
                            expect(field).to_have_value(maps[variant])
                        print(f"{width}px {'reopen' if reopened else 'edit'}: {verb}", flush=True)
                    if not reopened:
                        download(page, "studio-project-save", "studio-project-download", saved)
                        got_story, got_raw = parse_studio_project(saved.read_text())
                        got = parse_document(got_raw)
                        assert got.alternate_charset.char_bytes == upload.read_bytes()
                        assert got_story == story and replace(got, alternate_charset=None) == parse_document(expected)
                    else:
                        download(page, "native-game-export-button", "native-game-export-file", output / f"game-{width}.zip")
                except Exception:
                    page.screenshot(path=str(output / f"chrome-{width}-{reopened}-failure.png"), timeout=10000)
                    (output / f"chrome-{width}-{reopened}-aria.txt").write_text(page.locator("body").aria_snapshot())
                    raise
                finally:
                    page.context.close()
        app.close()
    for extension in ("studio.json", "zip"):
        assert (output / f"game-1440.{extension}").read_bytes() == (output / f"game-430.{extension}").read_bytes()


def witness(output, proc):
    rgb = tuple(tuple(color) for color in json.loads((output.parent / "palette.json").read_text())["rgb"])
    def crop():
        assert proc.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB").crop(AREA)
    def locations(image, baseline, wanted):
        return {i for i, (new, old) in enumerate(zip(image.getdata(), baseline.getdata(), strict=True))
                if new != old and max(abs(new[c] - wanted[c]) for c in range(3)) <= 25}
    obs, frames, before = {}, {}, {}
    for verb, variant in MODES:
        subprocess.run(["xdotool", "mousemove", "813", "232"], check=True, timeout=5)
        time.sleep(.35)
        baseline = crop()
        command = ["xdotool"]
        for x, y in (VERBS[verb], PANELS["status"][2]):
            command += ["mousemove", str(x), str(y), "sleep", ".15", "click", "1", "sleep", ".19"]
        subprocess.run([*command, "mousemove", "813", "232"], check=True, timeout=5)
        deadline = time.monotonic() + 8
        best = -1
        while time.monotonic() < deadline:
            candidate = crop()
            if (size := sum(ImageChops.difference(baseline, candidate).convert('L').histogram()[32:])) > best:
                best = size
                candidate.save(output / f"{verb}-candidate.png")
            moved = locations(candidate, baseline, rgb[variant])
            stable = locations(candidate, baseline, rgb[2])
            if len(moved) > 40 and len(stable) > 30:
                candidate.save(output / f"{verb}-ink.png")
                baseline.save(output / f"{verb}-before.png")
                assert not locations(candidate, baseline, rgb[1 - variant])
                frames[verb], before[verb] = candidate, baseline
                obs[verb] = (moved, stable)
                break
            time.sleep(.06)
        else:
            candidate.save(output / f"{verb}-missing.png")
            baseline.save(output / f"{verb}-before.png")
            diff = ImageChops.difference(baseline, candidate).getbbox()
            raise AssertionError(f"{verb} did not render both expected ink colors; crop diff {diff}, RGB {rgb}")
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if ImageChops.difference(baseline, crop()).getbbox() is None:
                break
            time.sleep(.06)
        else:
            raise AssertionError(f"{verb} did not clear to the same background")
    changed, unchanged = obs["Open"]
    assert obs["Open"] == obs["Close"] == obs["LookAt"] == obs["Pull"]
    assert changed.isdisjoint(unchanged)
    for verb in ("Close", "LookAt", "Pull"):
        assert not ImageChops.difference(before["Open"], before[verb]).getbbox()
        diff = {i for i, (a, b) in enumerate(zip(frames["Open"].getdata(), frames[verb].getdata(), strict=True)) if a != b}
        assert diff == (changed if verb != "Close" else set()), (verb, len(diff), len(changed))
    return {"changed_ink_pixels": len(changed), "unchanged_ink_pixels": len(unchanged), "rgb": rgb}


def native(output):
    archive = output / "game-430.zip"
    assert (output / "game-1440.zip").read_bytes() == archive.read_bytes()
    game = extract(archive, output / "linked")
    observed = station(game, output / "observations", game / "project.json",
                       service_check_only=True, service_observer=witness)
    assert observed["service_check_passed"]
    ends = station(game, output / "reference", game / "project.json")
    assert ends["passed"] and ends["native_both_endings_same_visible_consequence"] and ends["native_checkpoint_unchanged"]
    (output / "charset-colors.json").write_text(json.dumps({
        "passed": True, "measurements": observed["service_observation"], "both_endings_passed": True,
        "checkpoint_unchanged": True, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    (native if "--native" in sys.argv else browser)(output)
