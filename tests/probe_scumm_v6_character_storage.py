"""Source-level ScummC character arrays in unchanged ScummVM; not an authoring acceptance."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

from adventure_studio.scumm_live_caption import CAPTION_SET_KIND, SetCaptionValueStep, caption_variable_symbol
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_sequences import append_sequence_step
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS
from station_live_caption_scenario import CAPTION, PANEL, ROOM, VERB, seed

FIXTURE = Path(__file__).with_name("fixtures") / "character_storage_witness.json"
GRID = "CharacterStorageGrid"
PREFIX = "AS_CHARACTER_STORAGE"


def experiment(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    data = json.loads(FIXTURE.read_text())
    phases = data["phases"]
    story, raw = seed()
    # Existing text-value steps reserve the same global string storage used by
    # the normal verb renderer. Only the diagnostic export substitutes code.
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", CAPTION_SET_KIND,
                               None, None, GRID, None, subtitle="DECLARE GRID")
    for verb in ("Open", "Close", "Pull", "LookAt"):
        raw = append_sequence_step(raw, ROOM, PANEL, verb, CAPTION_SET_KIND,
                                   None, None, CAPTION, None, subtitle="CHAR " + verb)

    code, grid = map(caption_variable_symbol, (CAPTION, GRID))
    rewrite = lambda s: s.replace("ASCodeWitness", code).replace("ASGridWitness", grid)
    original = SetCaptionValueStep.scummc
    altered = []

    def statements(step, *args, **kwargs):
        if step.name != CAPTION or not step.text.startswith("CHAR "):
            return original(step, *args, **kwargs)
        verb = step.text.removeprefix("CHAR ")
        altered.append(verb)
        if verb == "Pull":
            return "saveLoadThing(2,1);"
        index = ("Open", "Close", "LookAt").index(verb)
        phase = phases[index]
        expected = phase["expected"]
        cells = [*expected["code"], *expected["grid"].values()]
        guard = " && ".join(f"{rewrite(address)} == {value}" for address, value in
                            zip(data["globals_observed"], cells, strict=True))
        event = f"{PREFIX}_{index + 1}"
        commands = [*map(rewrite, phase["statements"]), f"if ({guard}) {{",
                    f"setCurrentVerb({VERB});", f"setVerbNameString({code});", "redrawVerb();",
                    "dbgPrintBegin();", f'dbgPrint("{event}:%s{{{code}}}");',
                    *(("saveLoadThing(1,1);",) if index == 0 else ()),
                    "} else {", "dbgPrintBegin();", f'dbgPrint("{event}:INVALID-CELLS");', "}"]
        (output / f"source-{verb}.scummc.txt").write_text("\n".join(commands) + "\n")
        return "\n".join(commands)

    with patch.object(SetCaptionValueStep, "scummc", statements):
        archive = export_native_project(raw, upstream, output / "character-storage.zip", story_raw=story)
    assert set(altered) == {"Open", "Close", "Pull", "LookAt"}, altered
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    def observe(folder, process):
        from PIL import ImageGrab

        logfile = folder / "scummvm.log"
        savepath = Path(next(s.split("=", 1)[1] for s in process.args if s.startswith("--savepath=")))
        checkpoint = savepath / "tentacle.c01"

        def act(verb):
            click(VERBS[verb])
            click(PANELS["status"][2])

        def observation(expected_markers, predicate=lambda: True):
            timeout = time.monotonic() + 10
            while process.poll() is None and time.monotonic() < timeout:
                actual = re.findall(r"DEBUG: (AS_CHARACTER_STORAGE_[123]:[^\r\n]+)", logfile.read_text(errors="replace"))
                if any(marker.endswith("INVALID-CELLS") for marker in actual):
                    raise AssertionError(actual)
                if actual == expected_markers and predicate():
                    return
                time.sleep(.1)
            raise AssertionError((expected_markers, logfile.read_text(errors="replace")[-2000:]))

        marks = []
        for i, verb in enumerate(("Open", "Close", "LookAt"), 1):
            if i == 3:
                act("Pull")
                time.sleep(2)
            act(verb)
            marks.append(f"{PREFIX}_{i}:{phases[i-1]['expected']['caption']}")
            observation(marks, checkpoint.is_file)
            ImageGrab.grab().save(folder / f"stage-{i}.png")
        return {"diagnostic_markers": marks, "checkpoint_sha256": sha256(checkpoint.read_bytes()).hexdigest()}

    result = play_station(game, output / "stock", game / "project.json", service_check_only=True,
                          service_observer=observe, engine_debug=True)
    assert result["service_check_passed"]
    (output / "native-character-storage-research.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **result["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
