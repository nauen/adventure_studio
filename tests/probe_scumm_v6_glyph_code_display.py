"""Research bounded native code display, not a regular Studio authoring acceptance."""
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

SOURCE, COPY = "GlyphCodeRaw", CAPTION
EXPORTED_SOURCE, EXPORTED_COPY = map(caption_variable_symbol, (SOURCE, COPY))
CASES = (
    ("Open", "FULL", (65, 66, 49, 52), "AB14"),
    ("Close", "NUL", (65, 66, 0, 67), "AB"),
    ("Pull", "CONTROL", (65, 255, 67, 68), "INVALID"),
    ("LookAt", "TOO_LONG", (65,) * 270, "INVALID"),
)
RENDER_LIMIT = 269
IDX, N, ITEM, BAD = ("ASGameVar_Glyph" + suffix for suffix in ("Index", "Count", "Item", "Invalid"))


def script(verb):
    _, label, values, _ = next(case for case in CASES if case[0] == verb)
    source, dest = EXPORTED_SOURCE, EXPORTED_COPY
    out = [f"dimChar({source},{len(values)-1});"]
    if len(set(values)) == 1:
        out += [f"{IDX} = 0;", f"while ({IDX} < {len(values)}) {{",
                f"    {source}[{IDX}] = {values[0]};", f"    {IDX}++;", "}"]
    else:
        out += [f"{source}[{i}] = {v};" for i, v in enumerate(values)]
    out += [f"dimChar({dest},{min(len(values), RENDER_LIMIT)});", f"{IDX} = 0;", f"{N} = 0;", f"{BAD} = 0;",
            f"while ({IDX} < {len(values)}) {{",
            f"    {ITEM} = {source}[{IDX}];",
            f"    if ({ITEM} == 0) {IDX} = {len(values)};",
            f"    else if ({ITEM} < 32 || {ITEM} == 127 || {ITEM} == 255 || {N} >= {RENDER_LIMIT}) {{",
            f"        {BAD} = 1;",
            f"        {IDX} = {len(values)};",
            "    } else {",
            f"        {dest}[{N}] = {ITEM};",
            f"        {N}++;",
            f"        {IDX}++;",
            "    }",
            "}",
            f"{dest}[{N}] = 0;",
            f'if ({BAD}) {dest} = "INVALID";',  # deliberately explicit fixture choice
            f"setCurrentVerb({VERB});", f"setVerbNameString({dest});", "redrawVerb();",
            "dbgPrintBegin();", f'dbgPrint("AS_GLYPH_CODE_{label}:%s{{{dest}}}");']
    return "\n".join(out) + "\n"


def experiment(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw = seed()
    for verb, *_ in CASES:
        raw = append_sequence_step(raw, ROOM, PANEL, verb, CAPTION_SET_KIND, None, None, SOURCE, None, subtitle="")
        for key in ("Index", "Count", "Item", "Invalid"):
            raw = append_sequence_step(raw, ROOM, PANEL, verb, "Spielvariable setzen",
                                       None, None, "var:Glyph" + key, 0)
        raw = append_sequence_step(raw, ROOM, PANEL, verb, CAPTION_SET_KIND,
                                   None, None, COPY, None, subtitle="CODE COPY " + verb)
    original = SetCaptionValueStep.scummc

    def replacement(step, *args, **kwargs):
        if not step.text.startswith("CODE COPY "):
            return original(step, *args, **kwargs)
        verb = step.text.removeprefix("CODE COPY ")
        code = script(verb)
        (output / f"native-{verb}.scummc.txt").write_text(code)
        return code

    with patch.object(SetCaptionValueStep, "scummc", replacement):
        archive = export_native_project(raw, upstream, output / "glyph-code.zip", story_raw=story)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))

    def observe(folder, process):
        from PIL import ImageGrab
        log = folder / "scummvm.log"
        marks = []
        for verb, label, values, result in CASES:
            click((310, 534) if verb == "LookAt" else VERBS[verb])
            click(PANELS["status"][2])
            marks.append(f"AS_GLYPH_CODE_{label}:{result}")
            limit = time.monotonic() + 10
            while process.poll() is None and time.monotonic() < limit:
                seen = re.findall(r"DEBUG: (AS_GLYPH_CODE_[A-Z_]+:[^\r\n]+)", log.read_text(errors="replace"))
                if seen == marks:
                    break
                time.sleep(.10)
            else:
                raise AssertionError((marks, log.read_text(errors="replace")[-2000:]))
            ImageGrab.grab().save(folder / f"stage-{label}.png")
        return {"diagnostic_markers": marks, "source_control_byte_never_displayed": True}

    test = play_station(game, output / "stock", game / "project.json", engine_debug=True,
                        service_check_only=True, service_observer=observe)
    assert test["service_check_passed"]
    (output / "native-glyph-code-display-research.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **test["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    experiment(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
