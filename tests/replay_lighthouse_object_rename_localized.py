"""Small stock-ScummVM probe: story rename wins without disabling languages."""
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
from adventure_studio.localization import LanguageCatalog, LocalizedLine, canonical_catalog_json
from adventure_studio.scumm_dialogue_probe import _capture, _click, _manual_save_paths, _new_manual_save
from adventure_studio.scumm_language_runtime_probe import SCREEN_GUI_CLICK_Y
from adventure_studio.scumm_launch import door_center
from adventure_studio.scumm_project import parse_document
from adventure_studio.scumm_save_load_probe import (
    open_native_global_menu, verify_global_menu_ready, verify_loaded_language_selection,
)
from adventure_studio.story_localization import story_text_inventory, validate_story_catalog
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project, parse_studio_project_with_catalog
from adventure_studio.studio_sequences import append_sequence_step
from replay_lighthouse_object_rename import NOTE, NOTE_BORDER, NOTE_RGB, SENTENCE
from replay_saved_language_catalog import visible_language_labels


def run(output, scummc):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        story, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    native = append_sequence_step(native, "Harbor", "HarborNote", "Close", "Objekt umbenennen",
                                  None, None, "HarborNote", None, subtitle="Signalplan")
    document = parse_document(native)
    names = {"room.harbor.object.harbornote.label": "Hafennotiz",
             "room.harbor.object.door.label": "Kellertor"}
    inventory = story_text_inventory(document)
    assert names.keys() <= inventory.keys()
    catalog = LanguageCatalog("en", ("de", "en"), tuple(
        LocalizedLine(key, (("de", names.get(key, value)), ("en", value)))
        for key, value in inventory.items()
    ))
    validate_story_catalog(document, catalog)
    saved = output / "lighthouse-language-rename.studio.json"
    saved.write_text(canonical_studio_project(story, native, canonical_catalog_json(catalog)), encoding="utf-8")
    story, native, language = parse_studio_project_with_catalog(saved.read_text(encoding="utf-8"))
    compiled = export_native_project(native, scummc, output / "adventure.zip",
                                     story_raw=story, language_catalog_raw=language)
    game, slots, frames = (output / name for name in ("game", "saves", "frames"))
    for directory in (game, slots, frames):
        directory.mkdir()
    with ZipFile(compiled) as archive:
        hashes = {}
        for member in ("tentacle.000", "tentacle.001"):
            data = archive.read(member)
            hashes[member] = sha256(data).hexdigest()
            (game / member).write_bytes(data)

    args = ["scummvm", f"--path={game.resolve()}", f"--savepath={slots.resolve()}",
            f"--config={(output / 'native.ini').resolve()}"]
    process = None

    def stop():
        if process is not None and process.poll() is None:
            process.terminate()
            process.wait(timeout=5)

    def shot(label):
        _capture(frames, label)
        return frames / f"scummvm-{label}.png"

    def move(point):
        subprocess.run(["xdotool", "mousemove", *map(str, point)], check=True, timeout=5)

    def wait(check, label):
        deadline = time.monotonic() + 16
        while process.poll() is None and time.monotonic() < deadline:
            value = check()
            if value:
                return value
            time.sleep(.25)
        raise AssertionError(f"Missing native result: {label}")

    def room(label):
        def available():
            path = shot(label)
            with Image.open(path) as frame:
                visible = sum(all(abs(a - b) <= 8 for a, b in zip(pixel, NOTE_RGB))
                              for pixel in frame.convert("RGB").crop(NOTE_BORDER).getdata())
            return path if visible >= 64 and min(visible_language_labels(path)) >= 24 else None
        return wait(available, "authored room and both language controls")

    def sentence(label, point):
        _click(234, 563)  # Normal Close verb, without activating the object.
        move(point)
        time.sleep(.35)
        return shot(label)

    def select(language, label):
        _click({"de": 215, "en": 266}[language], SCREEN_GUI_CLICK_Y)
        move((10, 10))
        time.sleep(.8)
        return room(label)

    def difference(first, second):
        with Image.open(first) as a, Image.open(second) as b:
            diff = ImageChops.difference(a.convert("RGB").crop(SENTENCE), b.convert("RGB").crop(SENTENCE))
            return sum(max(pixel) >= 24 for pixel in diff.getdata())

    with (output / "scummvm.log").open("w") as log:
        process = subprocess.Popen([*args, "tentacle"], stdout=log, stderr=subprocess.STDOUT)
        try:
            en_start = room("english-initial")
            door = door_center(frames, "english-initial")
            original_en = sentence("english-original-note", NOTE)
            door_en = sentence("english-control-door", door)
            select("de", "german-before-rename")
            original_de = sentence("german-original-note", NOTE)
            door_de = sentence("german-control-door", door)
            assert difference(original_en, original_de) >= 80
            assert difference(door_en, door_de) >= 80

            sentence("before-reveal", NOTE)
            _click(*NOTE)
            time.sleep(1.2)
            renamed_de = sentence("german-renamed-note", NOTE)
            assert difference(renamed_de, original_de) >= 80
            select("en", "english-after-rename")
            renamed_en = sentence("english-renamed-note", NOTE)
            assert difference(renamed_en, renamed_de) <= 15
            assert difference(sentence("english-door-after-rename", door), door_en) <= 15
            selected_de = select("de", "german-after-rename")
            assert difference(sentence("german-door-after-rename", door), door_de) <= 15

            move((10, 10))
            previous = _manual_save_paths(slots)
            open_native_global_menu()
            time.sleep(1.5)
            verify_global_menu_ready(shot("save-menu"))
            _click(512, 367)
            time.sleep(1.5)
            _click(298, 285)
            time.sleep(1.5)
            subprocess.run(["xdotool", "type", "Lighthouse name and language"], check=True, timeout=5)
            _click(618, 414)
            slot = wait(lambda: _new_manual_save(slots, previous), "new native save")
            stop()
            process = subprocess.Popen([*args, f"--save-slot={int(slot.suffix[2:])}", "tentacle"],
                                       stdout=log, stderr=subprocess.STDOUT)
            move((10, 10))
            loaded = room("german-resumed")
            selector = verify_loaded_language_selection(en_start, selected_de, loaded)
            resumed = sentence("german-restored-note", NOTE)
            assert difference(resumed, renamed_de) <= 15
            assert difference(sentence("german-restored-door", door), door_de) <= 15
        finally:
            stop()
    (output / "native-localized-object-rename.json").write_text(json.dumps({
        "passed": True, "saved_sha256": sha256(saved.read_bytes()).hexdigest(), "linked_sha256": hashes,
        "archive_sha256": sha256(compiled.read_bytes()).hexdigest(), "slot": slot.name,
        "original_note_translation_delta": difference(original_en, original_de),
        "unrelated_door_translation_delta": difference(door_en, door_de),
        "renamed_note_language_delta": difference(renamed_en, renamed_de),
        "renamed_note_restored_delta": difference(renamed_de, resumed),
        "selector": selector,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
