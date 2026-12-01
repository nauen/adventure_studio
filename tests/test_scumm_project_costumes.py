"""Project-level native COST resources: typed JSON and deterministic export."""

import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from adventure_studio.scumm_costume_probe import gesture_fixture
from adventure_studio.scumm_project import (ActorAsset, GameDocument, canonical_json,
                                           export_document, parse_document)
from adventure_studio.scumm_assets import destination_fixture, scrolling_fixture


class ProjectCostumeTests(unittest.TestCase):
    def document(self):
        return GameDocument("NativeAdventure", (scrolling_fixture(), destination_fixture()),
                            (gesture_fixture(),))

    def test_round_trip_preserves_count_frames_and_indices(self):
        game = self.document()
        encoded = canonical_json(game)
        self.assertEqual(parse_document(encoded), game)
        self.assertEqual(canonical_json(parse_document(encoded)), encoded)
        self.assertIn('"COUNT"', encoded)
        self.assertIn('"index":24', encoded)

    def test_exports_compiler_inputs_from_project_document(self):
        with TemporaryDirectory() as tmp:
            game = parse_document(canonical_json(self.document()))
            export_document(game, Path(tmp))
            script = (Path(tmp) / "NativeGesture.scost").read_text(encoding="utf-8")
            self.assertIn("anim gesture @ 24", script)
            self.assertEqual(len(list(Path(tmp).glob("NativeGesture_*.bmp"))), 3)

    def test_player_costume_roundtrip_export_and_reset(self):
        from PIL import Image
        from adventure_studio.studio_actors import create_costume, set_ego_costume
        from adventure_studio.scumm_bootstrap import inject_actor_bindings
        from adventure_studio.studio_sequences import compose_story_project
        from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
        story = (Path(__file__).resolve().parents[1] / "examples" / "mini_story_chain.json").read_text()
        raw = compose_story_project(story)
        with TemporaryDirectory() as tmp:
            png = Path(tmp) / "player.png"
            Image.new("RGBA", (16, 24), (220, 35, 190, 255)).save(png)
            raw = create_costume(raw, str(png), "PlayerArt", True)
            with self.assertRaisesRegex(ValueError, "Unknown player costume"):
                set_ego_costume(raw, "Missing")
            selected = set_ego_costume(raw, "PlayerArt")
            doc = parse_document(selected)
            self.assertEqual(doc.ego_costume, "PlayerArt")
            self.assertEqual(compose_story_project(story, selected), selected)
            saved = canonical_studio_project(story, selected)
            self.assertEqual(json.loads(saved)["native"]["ego_costume"], "PlayerArt")
            restored_story, restored = parse_studio_project(saved)
            self.assertEqual(compose_story_project(restored_story, restored), selected)
            self.assertEqual(set_ego_costume(selected, None), raw)
            self.assertEqual(parse_studio_project(canonical_studio_project(story, raw))[1], raw)
            self.assertNotIn("ego_costume", json.loads(raw))
            export_document(doc, Path(tmp))
            self.assertIn("anim walk @ 8", (Path(tmp) / "PlayerArt.scost").read_text())
            self.assertIn("anim init @ 4", (Path(tmp) / "PlayerArt.scost").read_text())
            source = ('    cost egoCost = "devil.cost";\n'
                      '        setCurrentActor(hero);\n        initActor();\n'
                      '        setActorCostume(egoCost);\n')
            bound, header = inject_actor_bindings(source, "", (), doc.costumes, ("Harbor",), doc.ego_costume)
            self.assertIn('cost egoCost = "PlayerArt.cost";', bound)
            self.assertIn("setActorInitFrame(4);\n        setActorWalkFrame(8);\n"
                          "        setActorStandFrame(12);\n        setActorTalkFrame(16, 20);\n"
                          "        setActorCostume(egoCost);", bound)
            self.assertEqual(header, "")
            implicit = replace(doc.costumes[0], animations=tuple(
                replace(item, index=None) if item.name in ("init", "walk", "stand") else item
                for item in doc.costumes[0].animations))
            implicit_doc = parse_document(canonical_json(replace(doc, costumes=(implicit,))))
            bound, _ = inject_actor_bindings(source, "", (), implicit_doc.costumes,
                                             ("Harbor",), implicit_doc.ego_costume)
            self.assertIn("setActorInitFrame(1);\n        setActorWalkFrame(2);\n"
                          "        setActorStandFrame(3);\n        setActorTalkFrame(16, 20);\n"
                          "        setActorCostume(egoCost);", bound)
            with self.assertRaisesRegex(ValueError, "player costume setup"):
                inject_actor_bindings(source.replace("initActor();", ""), "", (), doc.costumes,
                                      ("Harbor",), doc.ego_costume)
            self.assertEqual(inject_actor_bindings(source, "", (), doc.costumes, ("Harbor",)), (source, ""))
            incomplete = replace(doc.costumes[0], animations=tuple(
                item for item in doc.costumes[0].animations if item.name != "walk"))
            with self.assertRaisesRegex(ValueError, "requires walk"):
                canonical_json(replace(doc, costumes=(incomplete,)))

    def test_npc_bootstrap_binds_authored_animation_roles_before_costume(self):
        from PIL import Image
        from adventure_studio.studio_actors import create_costume
        from adventure_studio.scumm_bootstrap import inject_actor_bindings

        with TemporaryDirectory() as tmp:
            png = Path(tmp) / "npc.png"
            Image.new("RGBA", (16, 24), (195, 40, 45, 255)).save(png)
            raw = canonical_json(self.document())
            raw = create_costume(raw, str(png), "AssistantCoat")
            raw = create_costume(raw, str(png), "WalkingCoat", playable=True)
            doc = parse_document(raw)
            actors = (ActorAsset("Assistant", "AssistantCoat", "Harbor", 160, 130, "W"),
                      ActorAsset("Technician", "WalkingCoat", "Cellar", 32, 85, "E"),
                      ActorAsset("Legacy", "NativeGesture", "Harbor", 60, 100, "S"))
            source = ('room Harbor;\n    cost egoCost = "devil.cost";\n'
                      '        // set VAR_EGO so we can use the *Ego* functions\n')
            header = "// define an actor for our hero\nactor hero;\n"
            bound, _ = inject_actor_bindings(source, header, actors, doc.costumes,
                                             ("Harbor", "Cellar"))
            self.assertIn("setCurrentActor(Assistant);\n        initActor();\n"
                          "        setActorInitFrame(12);\n        setActorStandFrame(12);\n"
                          "        setActorTalkFrame(16, 20);\n"
                          "        setActorCostume(AssistantCoatCost);", bound)
            self.assertIn("setCurrentActor(Technician);\n        initActor();\n"
                          "        setActorInitFrame(4);\n        setActorWalkFrame(8);\n"
                          "        setActorStandFrame(12);\n        setActorTalkFrame(16, 20);\n"
                          "        setActorCostume(WalkingCoatCost);", bound)
            self.assertIn("setCurrentActor(Legacy);\n        initActor();\n"
                          "        setActorCostume(NativeGestureCost);", bound)

    def test_legacy_document_has_no_costume_field(self):
        game = self.document()
        legacy = GameDocument(game.id, game.rooms)
        self.assertNotIn("costumes", json.loads(canonical_json(legacy)))
        self.assertEqual(parse_document(canonical_json(legacy)), legacy)

    def test_rejects_duplicate_costumes_and_unknown_commands(self):
        game = self.document()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            canonical_json(replace(game, costumes=(game.costumes[0], game.costumes[0])))
        data = json.loads(canonical_json(game))
        data["costumes"][0]["animations"][0]["directions"][0]["commands"].append("NOT_A_FRAME")
        with self.assertRaisesRegex(ValueError, "Unknown native costume"):
            parse_document(json.dumps(data))

    def test_rejects_unknown_costume_fields(self):
        data = json.loads(canonical_json(self.document()))
        data["costumes"][0]["frames"][0]["runtime_script"] = "malicious()"
        with self.assertRaises(ValueError):
            parse_document(json.dumps(data))

    def test_multiple_actor_bindings_round_trip(self):
        game = replace(self.document(), actors=(
            ActorAsset("Companion", "NativeGesture", "Harbor", 290, 110, "W", "Companion"),
            ActorAsset("Guide", "NativeGesture", "Cellar", 100, 120, "E"),
        ))
        self.assertEqual(parse_document(canonical_json(game)), game)
        self.assertEqual(len(json.loads(canonical_json(game))["actors"]), 2)

    def test_actor_reference_integrity_and_coordinates(self):
        game = self.document()
        for actor in (
            ActorAsset("Companion", "Absent", "Harbor", 20, 30),
            ActorAsset("Companion", "NativeGesture", "Absent", 20, 30),
            ActorAsset("Companion", "NativeGesture", "Harbor", -1, 30),
            ActorAsset("Companion", "NativeGesture", "Harbor", 20, 30, "UP"),
        ):
            with self.subTest(actor=actor), self.assertRaises(ValueError):
                canonical_json(replace(game, actors=(actor,)))
        actor = ActorAsset("Companion", "NativeGesture", "Harbor", 20, 30)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            canonical_json(replace(game, actors=(actor, actor)))

    def test_rejects_freeform_actor_script(self):
        game = replace(self.document(), actors=(ActorAsset(
            "Companion", "NativeGesture", "Harbor", 20, 30),))
        value = json.loads(canonical_json(game))
        value["actors"][0]["script"] = "setObjectState(door, 0);"
        with self.assertRaises(ValueError):
            parse_document(json.dumps(value))


if __name__ == "__main__":
    unittest.main()
