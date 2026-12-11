"""Source-only check: an initial DOBJ owner and a real native inventory entry differ."""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from zipfile import ZipFile

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.scumm_station_probe import run as station
from adventure_studio.scumm_toolchain import compile_story_game


def runner(mode, work):
    def compile_with_probe(args, **options):
        source = Path(args[-1])
        if Path(args[0]).name != "scc" or source.name not in ("bootstrap.scc", "Service.scc", "Service.compiler.scc"):
            return subprocess.run(args, **options)
        original = source.read_text()
        header = source.with_name("common.sch")
        old_header = header.read_text()
        text = original
        if source.name == "bootstrap.scc":
            anchor = "        startRoom(Control);"
            assert text.count(anchor) == 1
            call = {\n                "owner": "        setObjectOwner(Service::Relay,VAR_EGO);\n",\n                "pickup": "        pickupObject(Service::Relay,Service);\n",\n            }[mode]
            measurement = (
                "        ASStartProbeOwner = getObjectOwner(Service::Relay) == VAR_EGO;\n"
                "        ASStartProbeCount = getInventoryCount(VAR_EGO);\n"
                "        ASStartProbeItem = 0;\n"
                "        if(ASStartProbeCount) { ASStartProbeItem = findInventory(VAR_EGO,1) == Service::Relay; }\n"
                "        dbgPrintBegin();\n"
                '        dbgPrint("AS-START-INVENTORY %i{ASStartProbeOwner} %i{ASStartProbeCount} %i{ASStartProbeItem}");\n'
            )
            text = text.replace(anchor, call + anchor + "\n" + measurement, 1)
            declarations = "" if "room Service;" in old_header else "\nroom Service;\n"
            declarations += ("\nobject Service::Relay;\nint ASStartProbeOwner;\n"
                             "int ASStartProbeCount;\nint ASStartProbeItem;\n")
            header.write_text(old_header + declarations)
            (work / "bootstrap.before.scc").write_text(original)
            (work / "bootstrap.probe.scc").write_text(text)
        elif mode == "declaration":
            anchor = "    object Relay {\n"
            assert text.count(anchor) == 1
            text = text.replace(anchor, anchor + "        owner = hero;\n", 1)
            (work / "Service.before.scc").write_text(original)
            (work / "Service.probe.scc").write_text(text)
        try:
            source.write_text(text)
            return subprocess.run(args, **options)
        finally:
            source.write_text(original)
            header.write_text(old_header)
    return compile_with_probe


def run(browser, upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(browser) as archive:
        raw = archive.read("project.json").decode()
        story = archive.read("story.json")
    doc = parse_document(raw)
    assert doc.rooms[0].name == "Control"
    assert any(h.id == "Relay" and h.pickup for room in doc.rooms if room.name == "Service" for h in room.hotspots)
    # Archived original and DOBJ declaration both actually yielded 0/0/0.\n    # Compare an explicit runtime owner set with a real pickup on the same input.\n    wanted = {"owner": (1, 0, 0), "pickup": (1, 1, 1)}
    evidence = {}
    for mode, expected in wanted.items():
        work = output / mode
        work.mkdir()
        (work / "project.json").write_text(raw)
        (work / "story.json").write_bytes(story)
        export_document(doc, work / "resources")
        # The production exporter stages per-project assets in the toolchain example.
        toolchain = output.parent / (upstream.name + "-" + mode)
        shutil.copytree(upstream, toolchain, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        game = compile_story_game(work, toolchain, work / "game", runner=runner(mode, work))
        (game / "project.json").write_text(raw)

        def observe(native, process):
            assert process.poll() is None
            log = (native / "scummvm.log").read_text(errors="replace")
            matches = re.findall(r"AS-START-INVENTORY ([0-9]+) ([0-9]+) ([0-9]+)", log)
            assert len(matches) == 1, matches
            return tuple(map(int, matches[0]))

        proof = station(game, work / "native", game / "project.json",
                        service_observer=observe, service_check_only=True, engine_debug=True)
        measured = tuple(proof["service_observation"])
        assert measured == expected, (mode, measured, expected)
        evidence[mode] = {"owner_is_ego": measured[0], "actual_items": measured[1],
                          "first_item_is_relay": measured[2],
                          "linked": {name: sha256((game / name).read_bytes()).hexdigest()
                                     for name in ("tentacle.000", "tentacle.001")}}
        for path in (work / "native").glob("*.raw"):
            path.unlink()
    (output / "starting-inventory-proof.json").write_text(json.dumps({
        "passed": True, "source_probe_only": True, "states": evidence,
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
