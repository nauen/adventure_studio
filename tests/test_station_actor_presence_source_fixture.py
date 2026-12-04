from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from examples.build_station import EXAMPLE, author_project
from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_project import parse_studio_project
from station_actor_presence_source_fixture import ACTOR, ROOM, PRESENT, ABSENT, CASES, trial


class ActorPresenceFixture(unittest.TestCase):
    def test_existing_station_retains_all_old_verbs_and_actor_origin(self):
        with TemporaryDirectory() as work:
            snapshot = author_project(EXAMPLE.read_text(), Path(work))
        self.assertEqual(sha256(snapshot.encode()).hexdigest(),
                         "ec2a4fc58c0f6060767ab9d50bbe36940818000611a1db201fcbb8baf85b999c")
        _, native = parse_studio_project(snapshot)
        doc = parse_document(native)
        robot = next(actor for actor in doc.actors if actor.id == ACTOR)
        self.assertEqual((robot.room, robot.x, robot.y), ("Service", 288, 135))
        airlock = next(room for room in doc.rooms if room.name == ROOM)
        verbs = {(item.hotspot_id, item.verb) for item in doc.interaction_sequences if item.room == ROOM}
        self.assertTrue({(name, "Push") for name in
                         ("WindowPanel", "HatchPanel", "EvacuationPanel", "LaunchPanel")} <= verbs)
        self.assertFalse(verbs & {(item, verb) for item, verb, _ in CASES})
        revised = trial(scummc_room_source(airlock))
        self.assertIn(PRESENT, revised)
        self.assertIn(ABSENT, revised)
        self.assertEqual(revised.count("putActorAt(" + ACTOR), 2)

    def test_stock_query_is_in_pinned_classic_v6_inventory(self):
        root = Path(__file__).resolve().parents[1]
        source = root / "docs/scumm-v6-reference/scummc-surface.json"
        if not source.exists():
            source = Path("docs/scumm-v6-reference/scummc-surface.json")
        tables = json.loads(source.read_text())["builtin_tables"]
        entry = next(row for row in tables["scc_func_v6_v7"] if row["name"] == "getActorRoom")
        self.assertEqual((entry["opcode"], entry["declared_args"]), ("0x8C", 1))
