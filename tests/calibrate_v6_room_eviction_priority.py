"""One real memory wave with two unused, independently cached room witnesses."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from PIL import ImageGrab

from adventure_studio.scumm_dialogue_probe import _run
from adventure_studio.scumm_raw_pcm_voc import encode_raw_pcm
from adventure_studio.scumm_station_probe import PANELS, in_room, observation, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step, import_room_sound
from examples.build_station import EXAMPLE, author_project
from replay_station_v6_room_preload import CLICK
from test_v6_room_preload import HOTSPOT, LABEL, ROOM, VERB
from test_v6_room_retention_trace import PRESSURE_ALLOCATION, PRESSURE_FINISHED, ROOM_EVENT


CANDIDATES = ("CacheWitnessAlpha", "CacheWitnessBeta")
PRESSURE = "RoomHintPressure"


def priority_project(folder, *, with_actions=True):
    # Test-only unopened rooms avoid the engine's active-room protection and
    # Studio's startup lock. The four reference rooms and routes stay intact.
    document = json.loads(EXAMPLE.read_text())
    chapter = document["story"]["scenes"][0]["chapter_id"]
    document["story"]["scenes"].extend(
        {"id": resource, "chapter_id": chapter, "title": f"Speicherprobe {index}",
         "description": "Unbetretener Raum der Speicherprobe."}
        for index, resource in enumerate(CANDIDATES, 1)
    )
    document["story"]["puzzles"].extend(
        {"id": f"Enter{resource}", "title": f"Zugang Speicherprobe {index}",
         "scene_id": "Airlock", "requires": [], "opens_scene_id": resource}
        for index, resource in enumerate(CANDIDATES, 1)
    )
    story, native = parse_studio_project(author_project(json.dumps(document), folder))
    sound = folder / f"{PRESSURE}.voc"
    sound.write_bytes(encode_raw_pcm(bytes([128]) * 600_000).data)
    native = import_room_sound(native, ROOM, PRESSURE, str(sound))
    if not with_actions:
        return story, native
    actions = [(LABEL, CANDIDATES[0], None), ("Warten", None, 7),
               (LABEL, CANDIDATES[1], None), ("Warten", None, 7),
               ("Sound vorladen", PRESSURE, None)]
    for label, target, amount in actions:
        native = append_sequence_step(native, ROOM, HOTSPOT, VERB, label, None, None, target, amount)
    return story, native


def priority_events(previous, after_click):
    if CLICK not in after_click:
        raise AssertionError("The live status panel was not clicked")
    actions = after_click[after_click.index(CLICK):]
    waves = [m for m in PRESSURE_ALLOCATION.finditer(actions) if int(m[2]) >= 600_000]
    if len(waves) != 1 or PRESSURE_FINISHED not in actions[waves[0].end():]:
        raise AssertionError("The stock allocator did not complete exactly one pressure wave")
    if "triggerSound #" in actions:
        raise AssertionError("The pressure fixture must not be played")
    wave, = waves
    before, during = actions[:wave.start()], actions[wave.end():actions.index(PRESSURE_FINISHED, wave.end())]
    candidates = [int(m[2]) for m in ROOM_EVENT.finditer(before) if m[1] == "loadResource"]
    if len(candidates) != 2 or len(set(candidates)) != 2:
        raise AssertionError(f"Expected two physically loaded witness rooms, got {candidates}")
    old = {int(m[2]) for m in ROOM_EVENT.finditer(previous) if m[1] == "loadResource"}
    if old.intersection(candidates):
        raise AssertionError("A room witness was touched before the status panel")
    if any(m[1] == "nukeResource" and int(m[2]) in candidates for m in ROOM_EVENT.finditer(before)):
        raise AssertionError("A witness room was unloaded before memory pressure")
    evictions = [int(m[2]) for m in ROOM_EVENT.finditer(during)
                 if m[1] == "nukeResource" and int(m[2]) in candidates]
    if sorted(evictions) != sorted(candidates):
        raise AssertionError(f"Expected both witnesses to be evicted during the pressure wave; got {evictions}")
    return {"preloaded": candidates, "eviction_order": evictions, "pressure_bytes": int(wave[2])}


def observe(output, process):
    trace = output / "scummvm.log"

    def snapshot(label):
        ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(output / f"scummvm-{label}.png")
        return observation(output, label)

    before = snapshot("priority-before")
    assert in_room(before, "service")
    previous = trace.read_text(errors="replace")
    _run(["xdotool", "mousemove", "414", "562", "sleep", ".15", "click", "1",
          "sleep", ".20", "mousemove", *map(str, PANELS["status"][2]),
          "sleep", ".15", "click", "1", "sleep", ".15", "mousemove", "10", "10"], timeout=8)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and process.poll() is None:
        actions = trace.read_text(errors="replace")[len(previous):]
        wave = next((m for m in PRESSURE_ALLOCATION.finditer(actions) if int(m[2]) >= 600_000), None)
        if wave is None or PRESSURE_FINISHED not in actions[wave.end():]:
            time.sleep(.15)
            continue
        after = snapshot("priority-after")
        assert in_room(after, "service") and before["room_pixel"] == after["room_pixel"]
        for actor, (before_count, before_x) in before["actors"].items():
            after_count, after_x = after["actors"][actor]
            assert min(before_count, after_count) >= 800 and before_x is not None and after_x is not None
            assert abs(before_x - after_x) <= 2, (actor, before_x, after_x)
        return priority_events(previous, actions) | {"service_pixel": after["room_pixel"]}
    raise AssertionError("The stock pressure wave did not finish in the room-priority trial")


def run(compiler, output):
    game = output / "game"
    game.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, native = priority_project(Path(work))
    archive = output / "priority-control.zip"
    (output / "priority-control.studio.json").write_text(canonical_studio_project(story, native))
    export_native_project(native, compiler, archive, story_raw=story)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json"):
            (game / name).write_bytes(linked.read(name))
    replay = play_station(game, output / "trace", game / "project.json",
                          post_alarm_observer=observe, post_alarm_check_only=True)
    assert replay["post_alarm_check_passed"]
    result = replay["post_alarm_observation"]
    (output / "room-eviction-priority-baseline.json").write_text(json.dumps(result, indent=2) + "\n")
    assert result["preloaded"] == result["eviction_order"], result


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:3]))
