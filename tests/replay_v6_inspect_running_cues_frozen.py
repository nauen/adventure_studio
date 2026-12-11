"""Prove the frozen desktop normal and diagnostic files without running Chrome."""
import argparse
from hashlib import sha256
from pathlib import Path

from check_v6_named_native_inspection import native

DIGESTS = {
    "Open-diagnostic.zip": "b82ff6804ba99de1d780d85ce5729ccf9e9c76b26888f9a3f7ca5277bb2a7e38",
    "normal.zip": "8c321ed59f9b029cfe443c7ff508780f2aaf833b1ba07e4c9b023f3f6f576641",
}


def main(browser, output):
    for name, digest in DIGESTS.items():
        assert sha256((browser / name).read_bytes()).hexdigest() == digest
    errors = []
    for label, warmup, independently_running in (("unprimed", None, 0), ("primed", "LookAt", 1)):
        try:
            folder = output / label
            folder.mkdir(parents=True, exist_ok=True)
            native(browser / "normal.zip", browser / "Open-diagnostic.zip", folder,
                   value="cue-running:Cue1", readings=(0, 1), frame_area=(310, 347, 712, 370),
                   run_control=False, extra_readings=(("cue-running:GameCue1",
                      (independently_running, independently_running)),), target_verb="Open",
                   warmup_verb=warmup, warmup_seconds=1, target_point=(329, 270),
                   reset_walk=(480, 426) if warmup is not None else None, pause_color=(255, 222, 74))
        except (AssertionError, ValueError, RuntimeError) as error:
            errors.append(f"{label}: {error}")
    assert not errors, "\n".join(errors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("browser", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.browser, args.output)
