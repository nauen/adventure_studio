"""Exercise an authored VOC sound cue and Escape stop in stock ScummVM."""

from __future__ import annotations

from dataclasses import replace
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from .scumm_assets import destination_fixture, scrolling_fixture
from .scumm_launch import colored_item_center
from .scumm_project import GameDocument, canonical_json, export_document, parse_document
from .scumm_toolchain import compile_story_game
from .scumm_voc_fixture import original_voc_effect
from .studio_sequences import append_sequence_step, edit_voice_variant, set_sequence_skippable
from .scumm_project import SoundAsset


def run_sound_effect_probe(upstream: Path, destination: Path,
                           voice_line: bool = False,
                           localized: bool = False,
                           localized_story: bool = False) -> dict:
    """A real hotspot click plays a VOC; Escape applies the final stop cue."""
    sounds = [SoundAsset("BellSound", "Harbor", original_voc_effect(duration_ms=5000))]
    if localized:
        sounds.append(SoundAsset("GermanVoice", "Harbor",
                                 original_voc_effect(frequency=330, duration_ms=5000)))
    # Start at the demo walk destination without its moving camera: a
    # screenshot-derived hotspot click must refer to the current viewport.
    harbor = replace(scrolling_fixture(), ego_start_x=540, demo_walk_to_x=None)
    document = GameDocument("SoundEffects", (harbor, destination_fixture()),
                            sound_assets=tuple(sounds))
    raw = canonical_json(document)
    if voice_line:
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Gesprochene Zeile",
                                   None, None, "BellSound", None,
                                   subtitle="I hear the bell." if localized else "Ich höre die Glocke.")
        if localized:
            raw = edit_voice_variant(raw, "Harbor|Key|Close", 0, "de", "GermanVoice",
                                     "Ich höre die Glocke.")
    else:
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Sound starten",
                                   None, None, "BellSound", None)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Warten",
                                   None, None, None, 6)
        raw = append_sequence_step(raw, "Harbor", "Key", "Close", "Sound stoppen",
                                   None, None, "BellSound", None)
    raw = set_sequence_skippable(raw, "Harbor|Key|Close", True)
    build = destination / "build"
    resources = build / "resources"
    resources.mkdir(parents=True, exist_ok=True)
    (build / "project.json").write_text(raw, encoding="utf-8")
    parsed = parse_document(raw)
    export_document(parsed, resources)
    if localized_story:
        from .localization import LanguageCatalog, LocalizedLine, canonical_catalog_json
        from .story_localization import story_text_inventory
        from .scumm_language_package import build_language_package
        from .scumm_toolchain import _tool
        story = story_text_inventory(parsed)
        catalog = LanguageCatalog("en", ("de", "en"), tuple(
            LocalizedLine(key, (("de", "Schlüssel" if key == "room.harbor.object.key.label"
                                   else value), ("en", value)))
            for key, value in story.items()))
        font = Path(os.environ.get("ADVENTURE_STUDIO_LATIN_FONT",
                                   "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
        build_language_package(canonical_catalog_json(catalog), font, font,
                               _tool(upstream, "char"), resources)
    game_dir = compile_story_game(build, upstream, destination / "game",
                                  localize_story=localized_story)
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("Sound effect gameplay requires Xvfb")
    frames = destination / "screenshots"
    frames.mkdir(parents=True, exist_ok=True)

    def frame(name: str) -> None:
        screenshot = frames / f"scummvm-{name}.png"
        xwd = frames / f"scummvm-{name}.xwd"
        subprocess.run(["xwd", "-root", "-silent", "-out", str(xwd)],
                       check=True, timeout=10, stdout=subprocess.DEVNULL)
        subprocess.run(["convert", str(xwd), str(screenshot)], check=True, timeout=10,
                       stdout=subprocess.DEVNULL)

    pcm_path = destination / "sound-effect.raw"

    def activity(sample: bytes) -> float:
        return sum(value not in (0, 128) for value in sample) / len(sample) if sample else 0.0

    with (frames / "scummvm.log").open("w", encoding="utf-8") as log:
        game = subprocess.Popen(["scummvm", f"--path={game_dir.resolve()}", "tentacle"],
                                stdout=log, stderr=subprocess.STDOUT,
                                env={**os.environ, "SDL_AUDIODRIVER": "disk",
                                     "SDL_DISKAUDIOFILE": str(pcm_path)})
        try:
            time.sleep(6)
            if game.poll() is not None:
                raise RuntimeError("ScummVM exited before sound interaction")
            if localized:
                # The native keyboard language selector maps sorted 'de' to 1.
                subprocess.run(["xdotool", "key", "1"], check=True, timeout=10)
                time.sleep(2.5)
            before_start = pcm_path.stat().st_size
            time.sleep(1.2)
            frame("before")
            key_x, key_y = colored_item_center(frames, "before", (255, 220, 75))
            before_end = pcm_path.stat().st_size
            for x, y in ((234, 563), (key_x, key_y)):
                subprocess.run(["xdotool", "mousemove", str(x), str(y), "click", "1"],
                               check=True, timeout=10)
            start_at = time.monotonic()
            # Native walking time varies. Observe actual PCM onset instead of
            # sending Escape after an assumed walk duration. Keep the same
            # activity threshold and require sustained sound before skipping.
            deadline = start_at + 8
            while time.monotonic() < deadline:
                if game.poll() is not None:
                    raise RuntimeError("ScummVM exited before native sound onset")
                pcm = pcm_path.read_bytes()
                if len(pcm) - before_end >= 8192 and activity(pcm[-8192:]) > activity(pcm[before_start:before_end]) + 0.1:
                    onset_offset = len(pcm) - 8192
                    onset_seconds = time.monotonic() - start_at
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError("Native VOC sound never became audible before Escape")
            time.sleep(1)
            if voice_line:
                frame("speaking")
            stop_offset = pcm_path.stat().st_size
            subprocess.run(["xdotool", "key", "Escape"], check=True, timeout=10)
            time.sleep(1)
            after_start = pcm_path.stat().st_size
            time.sleep(1.6)
            after_end = pcm_path.stat().st_size
            time.sleep(0.4)
            frame("after")
            if game.poll() is not None:
                raise RuntimeError("ScummVM exited after skipped sound interaction")
        finally:
            game.terminate()
            try:
                game.wait(timeout=5)
            except subprocess.TimeoutExpired:
                game.kill()
                game.wait(timeout=5)

    pcm = pcm_path.read_bytes() if pcm_path.exists() else b""

    report = {
        "native_sound_id": "BellSound",
        "voice_line": voice_line,
        "localized": localized,
        "localized_story": localized_story,
        "selected_language": "de" if localized else None,
        "escape_sent": True,
        "pcm_bytes": len(pcm),
        "sound_onset_seconds_after_click": round(onset_seconds, 3),
        "before_click": round(activity(pcm[before_start:before_end]), 4),
        "during_sound": round(activity(pcm[onset_offset:stop_offset]), 4),
        "at_escape": round(activity(pcm[stop_offset - 8192:stop_offset]), 4),
        "after_escape": round(activity(pcm[after_start:after_end]), 4),
    }
    report["sound_effect_audible_and_stopped"] = bool(
        report["pcm_bytes"] >= 8192
        and min(before_end - before_start, stop_offset - onset_offset,
                after_end - after_start) >= 8192
        and report["at_escape"] > report["before_click"] + 0.1
        and report["during_sound"] > report["before_click"] + 0.1
        and report["during_sound"] > report["after_escape"] + 0.1)
    (destination / "sound-effect-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if not report["sound_effect_audible_and_stopped"]:
        raise RuntimeError(f"Native VOC sound did not start/stop audibly: {report}")
    return report


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] in ("--voice", "--localized", "--localized-story"):
        print(run_sound_effect_probe(Path(sys.argv[2]), Path(sys.argv[3]), voice_line=True,
                                     localized=sys.argv[1] in ("--localized", "--localized-story"),
                                     localized_story=sys.argv[1] == "--localized-story"))
    elif len(sys.argv) == 3:
        print(run_sound_effect_probe(Path(sys.argv[1]), Path(sys.argv[2])))
    else:
        raise SystemExit("Usage: python -m adventure_studio.scumm_sound_effect_probe [--voice|--localized|--localized-story] SCUMMC DESTINATION")
