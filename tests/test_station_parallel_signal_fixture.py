"""Contract for the isolated preflight; this is not the final Studio acceptance."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from station_parallel_signal_fixture import research_service_source


class StationParallelSignalFixtureTests(unittest.TestCase):
    def test_existing_station_service_yields_to_an_independent_status_action(self):
        with TemporaryDirectory() as work:
            _, native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
        doc = parse_document(native)
        room = next(r for r in doc.rooms if r.name == "Service")
        generated = inject_interaction_sequences(
            scummc_room_source(room), room.name, doc.interaction_sequences,
            doc.actors, doc.costumes, room, doc.sound_assets,
            inventory_rooms=doc.rooms, music_assets=doc.music_assets,
        )
        patched = research_service_source(generated)
        self.assertLess(patched.index("object AlarmPanel;"), patched.index("local script S02ParallelSignal()"))
        self.assertLess(
            patched.index('sound StationSiren = "StationSiren.soun";'),
            patched.index("local script S02ParallelSignal()"),
        )
        helper = patched.split("local script S02ParallelSignal() {", 1)[1].split("    }", 1)[0]
        self.assertLess(helper.index("startSound(StationSiren);"), helper.index("delaySeconds(3);"))
        self.assertLess(helper.index("delaySeconds(3);"), helper.index('egoSay("Warnsignal beendet");'))
        alarm = patched.split("object AlarmPanel {", 1)[1].split("    object ", 1)[0]
        self.assertIn("isScriptRunning(S02ParallelSignal)", alarm)
        self.assertNotIn("delaySeconds", alarm)
        status = patched.split("object StatusPanel {", 1)[1].split("    object ", 1)[0]
        self.assertIn("ASGameVar_AlarmAcknowledged = 1;", status)
        self.assertLess(status.index("stopScript(S02ParallelSignal);"), status.index("stopSound(StationSiren);"))
        self.assertNotIn('egoSay("Warnsignal beendet")', status)
        with self.assertRaisesRegex(ValueError, "Unexpected Station source layout"):
            research_service_source(patched)
