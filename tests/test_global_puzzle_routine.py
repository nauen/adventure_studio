"""One authored puzzle routine must be referenceable from either room."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.studio_export import export_native_project
from adventure_studio.scumm_project import global_cue_symbol, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_sequence_step, edit_room_cue_action, remove_room_cue, save_room_cue, sequence_steps,
)


def authored_diagnosis():
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw, cue = save_room_cue(raw, "Service", None, "Wartungsdiagnose", scope="game")
    for section, action, amount in (("steps", "Spielvariable setzen", 1), ("steps", "Warten", 4),
                                    ("steps", "Spielvariable setzen", 2), ("on_cancel", "Spielvariable setzen", -1)):
        raw = edit_room_cue_action(raw, "Service", cue, section, "append",
                                   kind=action, target_id="var:GemeinsameDiagnose", amount=amount)
    for room, target, verb in (("Service", "StatusPanel", "Pull"), ("Control", "Door", "Push")):
        raw = append_sequence_step(raw, room, target, verb, "Hintergrundablauf starten",
                                   None, None, cue, None)
    raw = append_sequence_step(raw, "Control", "Door", "Pull", "Hintergrundablauf stoppen", None, None, cue, None)
    return story, raw, cue


class GlobalPuzzleRoutineTest(unittest.TestCase):
    def test_existing_author_picks_one_game_wide_routine_in_two_rooms(self):
        story, raw, cue = authored_diagnosis()
        _, reopened = parse_studio_project(canonical_studio_project(story, raw))
        doc = parse_document(reopened)
        shared, = [x for x in doc.room_cues if x.id == cue]
        self.assertEqual(shared.scope, "game")
        self.assertEqual(sequence_steps(reopened, "Control|Door|Push"),
                         ("Hintergrundablauf starten: Wartungsdiagnose",))
        self.assertEqual(sequence_steps(reopened, "Control|Door|Pull"),
                         ("Hintergrundablauf stoppen: Wartungsdiagnose",))
        self.assertEqual({x.room for x in doc.interaction_sequences if
                          any(getattr(step, "cue_id", None) == cue for step in x.steps)},
                         {"Service", "Control"})
        with self.assertRaisesRegex(ValueError, "Entferne zuerst den Verweis"):
            remove_room_cue(reopened, "Service", cue)
        symbol = global_cue_symbol(shared)
        for room in (r for r in doc.rooms if r.name in ("Service", "Control")):
            source = inject_interaction_sequences(scummc_room_source(room), room.name, doc.interaction_sequences,
                                                  doc.actors, doc.costumes, room, doc.sound_assets,
                                                  inventory_rooms=doc.rooms, room_cues=doc.room_cues)
            self.assertIn(f"if (!isScriptRunning({symbol})) {symbol}();", source)
            self.assertNotIn(f"local script {symbol.split('::')[-1]}()", source)
            if room.name == "Service":
                self.assertIn(f"    script {symbol.split('::')[-1]}()", source)
                self.assertNotIn(f"stopScript({symbol});", source)
            else:
                self.assertIn(f"stopScript({symbol});", source)


def compiler_probe(compiler, output):
    output.mkdir(parents=True, exist_ok=True)
    story, raw, _ = authored_diagnosis()
    saved = output / "station-global-diagnosis.studio.json"
    saved.write_text(canonical_studio_project(story, raw), encoding="utf-8")
    archive = export_native_project(raw, compiler, output / "adventure.zip", story_raw=story)
    with ZipFile(archive) as linked:
        hashes = {name: sha256(linked.read(name)).hexdigest() for name in ("tentacle.000", "tentacle.001")}
    (output / "global-link-report.json").write_text(json.dumps({
        "linked_sha256": hashes, "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        "saved_sha256": sha256(saved.read_bytes()).hexdigest(),
    }, indent=2) + "\n")


if __name__ == "__main__":
    compiler_probe(*map(Path, sys.argv[1:]))
