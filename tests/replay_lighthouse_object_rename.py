"""Replay the exact Studio ZIP, with a separate model-only diagnostic mode."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

from PIL import Image, ImageChops

from examples.build_lighthouse import EXAMPLE, author_project
from adventure_studio.scumm_dialogue_probe import _capture, _click, _manual_save_paths, _new_manual_save
from adventure_studio.scumm_save_load_probe import open_native_global_menu, verify_global_menu_ready
from adventure_studio.scumm_project import RenameObjectStep, parse_document
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step

NOTE = (448, 400)
NOTE_BORDER = (432, 384, 464, 416)
SENTENCE = (320, 472, 706, 492)


def run(output, source, *, browser):
    output.mkdir(parents=True, exist_ok=True)
    if browser:
        saved = source / "lighthouse-rename.studio.json"
        compiled = source / "adventure.zip"
        provenance = json.loads((source / "browser-object-rename.json").read_text())
        assert provenance["passed"]
        assert sha256(saved.read_bytes()).hexdigest() == provenance["saved_sha256"]
    else:
        with tempfile.TemporaryDirectory() as work:
            story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        native = append_sequence_step(native, "Harbor", "HarborNote", "Close", "Objekt umbenennen",
                                      None, None, "HarborNote", None, subtitle="Signalplan")
        saved = output / "lighthouse-rename.studio.json"
        saved.write_text(canonical_studio_project(story, native), encoding="utf-8")
        story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
        compiled = export_native_project(native, source, output / "adventure.zip", story_raw=story)
    story, native = parse_studio_project(saved.read_text(encoding="utf-8"))
    project = parse_document(native)
    sequence, = [s for s in project.interaction_sequences
                 if (s.room, s.hotspot_id, s.verb) == ("Harbor", "HarborNote", "Close")]
    assert sequence.steps == (RenameObjectStep("HarborNote", "Signalplan"),)
    game, slots, frames = (output / name for name in ("game", "saves", "frames"))
    for directory in (game, slots, frames):
        directory.mkdir()
    with ZipFile(compiled) as archive:
        assert parse_document(archive.read("project.json").decode()) == project
        assert json.loads(archive.read("story.json")) == json.loads(story)
        hashes = {}
        for name in ("tentacle.000", "tentacle.001"):
            data = archive.read(name)
            (game / name).write_bytes(data)
            hashes[name] = sha256(data).hexdigest()
    if browser:
        assert hashes == provenance["linked_sha256"]
        assert sha256(compiled.read_bytes()).hexdigest() == provenance["archive_sha256"]

    def move(point):
        subprocess.run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)

    def capture(name):
        _capture(frames, name)
        return frames / f"scummvm-{name}.png"

    def note_visible(frame):
        with Image.open(frame) as image:
            region = image.convert("RGB").crop(NOTE_BORDER)
            return sum(all(abs(a - b) <= 8 for a, b in zip(pixel, (225, 80, 180)))
                       for pixel in region.getdata()) >= 64

    def wait(process, witness, label):
        deadline = time.monotonic() + 16
        while time.monotonic() < deadline and process.poll() is None:
            result = witness()
            if result:
                return result
            time.sleep(.25)
        raise AssertionError(f"Missing native result: {label}")

    def command(name):
        _click(234, 563)  # Existing Close verb.
        move(NOTE)
        time.sleep(.35)
        return capture(name)

    def difference(first, second):
        with Image.open(first) as a, Image.open(second) as b:
            diff = ImageChops.difference(a.convert("RGB").crop(SENTENCE), b.convert("RGB").crop(SENTENCE))
            return sum(max(pixel) >= 24 for pixel in diff.getdata())

    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={slots.resolve()}",
            f"--config={(output / 'native.ini').resolve()}"]

    with (output / "scummvm.log").open("w") as log:
        process = subprocess.Popen([*args, "tentacle"], stdout=log, stderr=subprocess.STDOUT)
        try:
            wait(process, lambda: note_visible(capture("harbor-before")), "the original HarborNote")
            before = command("label-before")
            _click(*NOTE)
            time.sleep(1.2)
            after = command("label-after")
            assert difference(before, after) >= 80
            move((10, 10))
            previous = _manual_save_paths(slots)
            open_native_global_menu()
            time.sleep(1.5)
            verify_global_menu_ready(capture("save-menu"))
            _click(512, 367)
            time.sleep(1.5)
            _click(298, 285)
            time.sleep(1.5)
            subprocess.run(["xdotool", "type", "Lighthouse rename"], check=True, timeout=5)
            _click(618, 414)
            slot = wait(process, lambda: _new_manual_save(slots, previous), "new native save")
        finally:
            process.terminate()
            process.wait(timeout=5)

        process = subprocess.Popen([*args, f"--save-slot={int(slot.suffix[2:])}", "tentacle"],
                                   stdout=log, stderr=subprocess.STDOUT)
        try:
            wait(process, lambda: note_visible(capture("harbor-loaded")), "original object after load")
            time.sleep(.4)
            loaded = command("label-loaded")
            assert difference(loaded, after) <= 15
            assert difference(loaded, before) >= 80
        finally:
            process.terminate()
            process.wait(timeout=5)

    (output / "native-object-rename.json").write_text(json.dumps({
        "passed": True, "browser_export": browser, "archive_sha256": sha256(compiled.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
        "linked_sha256": hashes, "slot": slot.name,
        "changed_pixels": difference(before, after), "restored_pixels": difference(after, loaded),
    }, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] != "--browser"):
        raise SystemExit("usage: replay_lighthouse_object_rename.py OUTPUT SCUMMC_OR_BROWSER_DIR [--browser]")
    run(Path(sys.argv[1]), Path(sys.argv[2]), browser=len(sys.argv) == 4)
