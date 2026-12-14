"""Small stock-VM probe for the room-zone transition contract, not an authoring proof."""
from pathlib import Path
import json
import re
import sys
import time
from tempfile import TemporaryDirectory

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_toolchain import compile_story_game
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from station_assigned_walkbox_fixture_contract import prepare

PREFIX = "AS_ZONE_PROBE_"


def seed():
    with TemporaryDirectory() as work:
        _, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = prepare(raw)
    for verb, x in (("Open", 56), ("Close", 288)):
        raw = append_sequence_step(raw, "Service", "StatusPanel", verb, "Actor laufen lassen",
                                   "SpeakerRobot", None, None, None, x, 135)
    return raw


def instrument_fixture(path):
    source = path.read_text()
    entry = "    local script entry() {\n"
    assert source.count(entry) == 1
    end = source.index("\n    }\n", source.index(entry)) + 1
    source = source[:end] + "        ASZoneProbe();\n" + source[end:]
    watcher = '''    local script ASZoneProbe() {
        int ZoneBefore;
        int ZoneAfter;
        breakScript();
        ZoneBefore = (getActorRoom(SpeakerRobot) == VAR_ROOM && getActorWalkBox(SpeakerRobot) == 1);
        while(1) {
            breakScript();
            ZoneAfter = (getActorRoom(SpeakerRobot) == VAR_ROOM && getActorWalkBox(SpeakerRobot) == 1);
            if(ZoneAfter != ZoneBefore) {
                ZoneBefore = ZoneAfter;
                dbgPrintBegin();
                if(ZoneAfter) {
                    dbgPrint("AS_ZONE_PROBE_ENTER");
                } else {
                    dbgPrint("AS_ZONE_PROBE_EXIT");
                }
            }
        }
    }

'''
    path.write_text(source.replace(entry, watcher + entry, 1))


def run(upstream, output):
    from PIL import ImageGrab
    from adventure_studio.scumm_station_probe import ACTORS, PANELS, _click, _measure, run as play_station
    from replay_station_cue_capture import VERBS

    raw = seed()
    build = output / "build"
    build.mkdir(parents=True, exist_ok=True)
    (build / "project.json").write_text(raw)
    export_document(parse_document(raw), build / "resources")
    instrument_fixture(build / "resources" / "Service.scc")
    game = compile_story_game(build, upstream, output / "linked")

    def witness(folder, process):
        log = folder / "scummvm.log"
        def history():
            return re.findall(r"DEBUG: " + PREFIX + r"(ENTER|EXIT)", log.read_text(errors="replace"))

        def stable(expected, seconds):
            limit = time.monotonic() + seconds
            while process.poll() is None and time.monotonic() < limit:
                assert history() == expected, history()
                time.sleep(.1)
            assert process.poll() is None

        def move(verb, wanted_x, expected):
            color, region, _, _ = ACTORS["robot"]
            _click(*VERBS[verb])
            time.sleep(.32)
            _click(*PANELS["status"][2])
            deadline = time.monotonic() + 16
            while process.poll() is None and time.monotonic() < deadline:
                image = ImageGrab.grab()
                pixels, x = _measure(image, region, color)
                if history() == expected and pixels > 500 and x is not None and abs(x - wanted_x) < 6:
                    image.save(folder / (verb + "-" + str(len(expected)) + ".png"))
                    return
                time.sleep(.1)
            ImageGrab.grab().save(folder / ("unreached-" + verb + ".png"))
            raise AssertionError((verb, wanted_x, expected, history()))

        stable([], 2)
        move("Open", 56, ["ENTER"])
        stable(["ENTER"], 2)
        move("Close", 288, ["ENTER", "EXIT"])
        stable(["ENTER", "EXIT"], 2)
        move("Open", 56, ["ENTER", "EXIT", "ENTER"])
        stable(["ENTER", "EXIT", "ENTER"], 2)
        return {"ordered_crossings": history(), "no_initial_event": True, "no_event_when_waiting": True}

    result = play_station(game, output / "observed", build / "project.json", service_check_only=True,
                          service_observer=witness, engine_debug=1)
    assert result["service_check_passed"]
    (output / "walkbox-edges.json").write_text(json.dumps(result["service_observation"], indent=2) + "\n")


if __name__ == "__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
