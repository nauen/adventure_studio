"""Replay the exact Studio export using the Lighthouse acceptance driver."""
from hashlib import sha256
import inspect
import json
from pathlib import Path
import re
import subprocess
import sys
import time

from PIL import ImageChops, ImageGrab

from adventure_studio import scumm_dialogue_probe as lighthouse
from adventure_studio.scumm_inspection_watches import NativeInspectionWatches, inspection_watch_groups
from adventure_studio.scumm_native_inspection import NativeInspectionPoint
from check_v6_named_native_inspection import extract


def replay(output):
    archive = output / "diagnostic-430.zip"
    normal_archive = output / "normal-430.zip"
    diagnostic = extract(archive, output / "diagnostic-linked")
    normal = extract(normal_archive, output / "normal-linked")
    decode = bytes(n ^ 0x69 for n in range(256))
    before = b"AS-DIAG ([a-z0-9]{12}) before"
    markers = tuple(dict.fromkeys(m.decode() for m in re.findall(
        before, (diagnostic / "tentacle.001").read_bytes().translate(decode))))
    assert len(markers) == 3 and b"AS-DIAG " not in (normal / "tentacle.001").read_bytes().translate(decode)
    watches = NativeInspectionWatches(tuple(NativeInspectionPoint("recipe", item, marker)
                                           for item, marker in zip(("Wire", "BrokenFuse", "RepairedFuse"), markers)))
    expected = ((("Wire", 1, 0), ("BrokenFuse", 1, 0), ("RepairedFuse", 0, 1)),) * 2
    seen = []

    def after_clicks(folder, process, label):
        log = folder / "scummvm.log"
        deadline = time.monotonic() + 8
        phase_marker = f"AS-DIAG {markers[-1]} after "
        while time.monotonic() < deadline:
            assert process.poll() is None
            if log.read_text(errors="replace").count(phase_marker) == len(seen) + 1:
                break
            time.sleep(.08)
        else:
            raise AssertionError("Missing complete ownership measurement")
        frame = ImageGrab.grab().convert("RGB")
        area = (360, 255, 664, 421)
        time.sleep(.45)
        stable = ImageGrab.grab().convert("RGB")
        assert ImageChops.difference(frame.crop(area), stable.crop(area)).getbbox() is None
        stable.save(folder / f"{label}-paused.png")
        subprocess.run(["xdotool", "key", "Return"], check=True, timeout=5)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            resumed = ImageGrab.grab().convert("RGB")
            mask = ImageChops.difference(stable.crop(area), resumed.crop(area)).convert("L")
            if sum(mask.histogram()[35:]) > 300:
                resumed.save(folder / f"{label}-continued.png")
                seen.append(label)
                return
            time.sleep(.08)
        raise AssertionError("The test point did not continue after Return")

    # Adapt the existing test driver only. Linked game/project bytes remain untouched.
    driver = inspect.getsource(lighthouse.run)
    replacements = (
        ('args = ["scummvm", f"--path={game_directory.resolve()}"]',
         'args = ["scummvm", "-d1", f"--path={game_directory.resolve()}"]'),
        ('                    await_frame(label, combined)',
         '                    after_clicks(output, process, label)\n                    await_frame(label, combined)'),
    )
    for old, new in replacements:
        assert driver.count(old) == 1
        driver = driver.replace(old, new)
    namespace = {**vars(lighthouse), "after_clicks": after_clicks}
    exec(compile(driver, "<Lighthouse test driver with recipe observer>", "exec"), namespace)
    options = dict(reward_rgb=(255, 220, 75), bound_actor_rgb=(195, 40, 45),
                   bound_actor_region=(192, 184, 832, 472))
    control = lighthouse.run(normal, output / "native-normal", **options)
    trial = namespace["run"](diagnostic, output / "native-diagnostic", **options)
    for result in (control, trial):
        assert result["passed"]
        assert [result.get("uninterrupted_native_ending_exit_code"),
                result.get("loaded_native_ending_exit_code")] == [0, 0]
    assert len(seen) == 2, seen
    observed = inspection_watch_groups(
        (output / "native-diagnostic" / "scummvm.log").read_text(errors="replace").splitlines(), watches)
    assert observed == expected, observed
    (output / "recipe-evidence.json").write_text(json.dumps({
        "passed": True, "recipe_readings": observed, "observed_continuations": seen,
        "normal_sha256": sha256(normal_archive.read_bytes()).hexdigest(),
        "diagnostic_sha256": sha256(archive.read_bytes()).hexdigest(),
        "both_endings_passed": True,
    }, indent=2) + "\n")


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
