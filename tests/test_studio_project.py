"""Combined Studio project must preserve all supported native authoring data."""
import json
import unittest
from dataclasses import fields, replace
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from adventure_studio.music_demo import original_midi_theme
from adventure_studio.scumm_assets import RoomAsset
from adventure_studio.scumm_project import (
    GameDocument, DialogueVoiceCue, SpeakingSequenceTemplate, canonical_json,
    export_document, parse_document,
)
from adventure_studio.scumm_voc_fixture import original_voc_effect
from adventure_studio.studio_actors import create_costume
from adventure_studio.studio_project import (
    NATIVE_FIELDS, ROOM_OVERRIDE_FIELDS, canonical_studio_project, parse_studio_project,
)
from adventure_studio.studio_sequences import (
    append_sequence_step, compose_story_project, import_room_music, import_room_sound,
    set_default_voice_language,
)
from adventure_studio.story_document import canonical_story_json, parse_story_document

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class StudioProjectPersistenceTests(unittest.TestCase):
    def test_translation_catalog_survives_combined_save_and_reopen(self):
        from adventure_studio.localization import LanguageCatalog, LocalizedLine, canonical_catalog_json
        from adventure_studio.story_localization import story_text_inventory, validate_story_catalog
        from adventure_studio import studio_project

        story = (EXAMPLES / "mini_story.json").read_text(encoding="utf-8")
        native = compose_story_project(story)
        translated = LanguageCatalog("en", ("de", "en"), tuple(
            LocalizedLine(key, (("de", "Übersetzt"), ("en", value)))
            for key, value in story_text_inventory(parse_document(native)).items()))
        catalog = canonical_catalog_json(translated)
        validate_story_catalog(parse_document(native), translated)

        old = canonical_studio_project(story, native)
        new = canonical_studio_project(story, native, language_catalog_raw=catalog)
        self.assertEqual(json.loads(old)["format_version"], 1)
        self.assertEqual(json.loads(new)["format_version"], 2)
        restored_story, restored_native, restored_catalog = studio_project.parse_studio_project_with_catalog(new)
        self.assertEqual(restored_catalog, catalog)
        self.assertEqual((restored_story, restored_native), parse_studio_project(old))
        self.assertEqual(parse_studio_project(new), parse_studio_project(old))
        self.assertIsNone(studio_project.parse_studio_project_with_catalog(old)[2])
        self.assertEqual(canonical_studio_project(restored_story, restored_native, restored_catalog), new)

        broken = json.loads(new)
        broken["language_catalog"]["languages"] = []
        with self.assertRaises(ValueError):
            parse_studio_project(json.dumps(broken))

    def test_native_model_fields_are_explicitly_accounted_for(self):
        # Story owns the identity, room list and generated narrative rules.
        # Every other top-level field and room authoring field needs a
        # persistence decision when extending the native data model.
        self.assertEqual(NATIVE_FIELDS, {f.name for f in fields(GameDocument)} - {"id", "rooms"})
        self.assertEqual(ROOM_OVERRIDE_FIELDS, {f.name for f in fields(RoomAsset)}
                         - {"name", "goal_text", "combine_rules", "talk_rules"})

    def test_named_object_properties_survive_combined_project_and_story_sync(self):
        from adventure_studio.studio_sequences import (
            author_object_starting_classes, create_object_class, set_sequence_condition,
        )

        story = (EXAMPLES / "lighthouse_story.json").read_text(encoding="utf-8")
        raw, slot = create_object_class(compose_story_project(story), "Prüfpflichtig")
        raw = author_object_starting_classes(raw, "LanternRoom", "LightSwitch", [slot])
        raw = append_sequence_step(raw, "LanternRoom", "Back4", "Push", "Objektklasse entfernen",
                                   None, None, f"property:LightSwitch:{slot}", None)
        raw = set_sequence_condition(raw, "LanternRoom|Back4|Push",
                                     f"native:object-class:LightSwitch:has@{slot}", None)
        saved = canonical_studio_project(story, raw)
        restored_story, restored = parse_studio_project(saved)
        self.assertEqual(parse_document(restored), parse_document(raw))
        self.assertEqual(canonical_studio_project(restored_story, restored), saved)

        edited = json.loads(restored_story)
        edited["story"]["chapters"][0]["title"] += " II"
        self.assertEqual(parse_document(compose_story_project(json.dumps(edited), restored)), parse_document(raw))

    def test_audio_voice_and_templates_survive_combined_project_and_story_sync(self):
        story = canonical_story_json(parse_story_document(
            (EXAMPLES / "lighthouse_story.json").read_text(encoding="utf-8")))
        raw = compose_story_project(story)
        with TemporaryDirectory() as temporary:
            directory = Path(temporary)
            midi = original_midi_theme()
            (directory / "theme.mid").write_bytes(midi)
            raw = import_room_music(raw, "Harbor", "HarborTheme", str(directory / "theme.mid"))
            sounds = {}
            for name, frequency, room in (("VoiceDE", 440, "Harbor"),
                                          ("VoiceEN", 550, "Harbor"),
                                          ("SwitchSound", 660, "LanternRoom")):
                payload = original_voc_effect(frequency)
                sounds[name] = payload
                path = directory / (name + ".voc")
                path.write_bytes(payload)
                raw = import_room_sound(raw, room, name, str(path))
            raw = set_default_voice_language(raw, "de")
            raw = append_sequence_step(raw, "LanternRoom", "LightSwitch", "Push",
                                       "Sound starten", None, None, "SwitchSound", None)
            png = directory / "costume.png"
            Image.new("RGBA", (16, 24), (200, 80, 90, 255)).save(png)
            raw = create_costume(raw, str(png), "SpeechCostume")
            doc = parse_document(raw)
            harbor = next(r for r in doc.rooms if r.name == "Harbor")
            npc = next(h for h in harbor.hotspots if h.id == "HarborMaster")
            costume = next(c for c in doc.costumes if c.name == "SpeechCostume")
            voice = DialogueVoiceCue("room.harbor.object.harbormaster.talk.0",
                                    npc.talk_lines[0], "VoiceDE", (("en", "VoiceEN"),))
            template = SpeakingSequenceTemplate("Greeting", costume.name,
                                               (costume.frames[0].id, costume.frames[0].id))
            doc = replace(doc, dialogue_voice_cues=(voice,), speaking_sequence_templates=(template,))
            raw = canonical_json(doc)
            self.assertEqual(compose_story_project(story, raw), raw)
            saved = canonical_studio_project(story, raw)
            layer = json.loads(saved)["native"]
            self.assertEqual(layer["room_overrides"]["Harbor"]["music_id"], "HarborTheme")
            self.assertEqual(layer["default_voice_language"], "de")
            self.assertEqual(len(layer["sound_assets"]), 3)
            self.assertEqual(len(layer["music_assets"]), 1)
            self.assertEqual(len(layer["dialogue_voice_cues"]), 1)
            self.assertEqual(len(layer["speaking_sequence_templates"]), 1)
            restored_story, restored = parse_studio_project(saved)
            self.assertEqual(restored_story, story)
            self.assertEqual(parse_document(restored), doc)
            self.assertEqual(compose_story_project(restored_story, restored), raw)
            self.assertEqual(canonical_studio_project(restored_story, restored), saved)

            # A Story-only title edit must not erase unrelated native assets.
            edited = json.loads(story)
            edited["story"]["chapters"][0]["title"] += " II"
            updated = compose_story_project(json.dumps(edited), restored)
            self.assertEqual(parse_document(updated), doc)
            resources = directory / "resources"
            export_document(parse_document(updated), resources)
            self.assertEqual((resources / "HarborTheme.mid").read_bytes(), midi)
            for name, payload in sounds.items():
                self.assertEqual((resources / (name + ".voc")).read_bytes(), payload)

            # Reject missing resources and dangling references at load time;
            # never quietly strip the sequence or voice binding to make it valid.
            for field in ("music_assets", "sound_assets", "costumes"):
                broken = json.loads(saved)
                del broken["native"][field]
                with self.subTest(field=field), self.assertRaises(ValueError):
                    parse_studio_project(json.dumps(broken))

    def test_story_cannot_silently_remove_authored_room_layout(self):
        from adventure_studio.studio_sequences import (
            author_room_camera_plan, author_room_walkbox, import_room_zplane,
        )

        story = (EXAMPLES / "mini_story_chain.json").read_text(encoding="utf-8")
        smaller = (EXAMPLES / "mini_story.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        # Ordinary generated rooms can still be removed by editing Story.
        self.assertEqual(compose_story_project(smaller, raw),
                         compose_story_project(smaller))
        with TemporaryDirectory() as temporary:
            archive = next(r for r in parse_document(raw).rooms if r.name == "Archive")
            mask = Path(temporary) / "mask.png"
            Image.new("L", (archive.geometry.room_width, archive.geometry.room_height),
                      255).save(mask)
            authored = {
                "walkbox": author_room_walkbox(raw, "Archive", 1,
                                               "24,80; 296,80; 296,145; 24,145"),
                "zplane": import_room_zplane(raw, "Archive", 1, str(mask)),
                "camera": author_room_camera_plan(raw, "Archive", 60, 100,
                                                  "set:160;follow_ego"),
                "ego start": author_room_camera_plan(raw, "Archive", 80, 110, ""),
            }
            for feature, project in authored.items():
                with self.subTest(feature=feature):
                    _, restored = parse_studio_project(canonical_studio_project(story, project))
                    self.assertEqual(parse_document(restored), parse_document(project))
                    self.assertEqual(compose_story_project(story, restored), project)
                    with self.assertRaisesRegex(ValueError, "Story removed room with authored layout: Archive"):
                        compose_story_project(smaller, restored)
                    with self.assertRaisesRegex(ValueError, "Story removed room with authored layout: Archive"):
                        canonical_studio_project(smaller, restored)

    def test_story_cannot_silently_remove_room_with_authored_object_art(self):
        from adventure_studio.studio_sequences import (
            import_object_open_image, import_object_third_image, import_object_zplane,
        )

        story = json.loads((EXAMPLES / "mini_story_chain.json").read_text(encoding="utf-8"))
        story["story"]["items"].append({
            "id": "ArchiveStatue", "name": "Statue", "description": "Eine Statue.",
            "scene_id": "Archive", "role": "decoration",
        })
        story_raw = json.dumps(story)
        smaller = (EXAMPLES / "mini_story.json").read_text(encoding="utf-8")
        raw = compose_story_project(story_raw)
        self.assertEqual(compose_story_project(smaller, raw), compose_story_project(smaller))
        room = next(r for r in parse_document(raw).rooms if r.name == "Archive")
        hotspot = next(h for h in room.hotspots if h.id == "ArchiveStatue")
        with TemporaryDirectory() as temporary:
            image = Path(temporary) / "state.png"
            mask = Path(temporary) / "mask.png"
            size = (hotspot.width, hotspot.height)
            Image.new("RGB", size, room.palette[1]).save(image)
            Image.new("L", size, 255).save(mask)
            second = import_object_open_image(raw, room.name, hotspot.id, str(image))
            third = import_object_third_image(second, room.name, hotspot.id, str(image))
            masked = import_object_zplane(raw, room.name, hotspot.id, str(mask))
            for feature, project in (("IM02", second), ("IM03", third), ("Z-mask", masked)):
                with self.subTest(feature=feature):
                    _, restored = parse_studio_project(canonical_studio_project(story_raw, project))
                    self.assertEqual(parse_document(restored), parse_document(project))
                    for operation in (compose_story_project, canonical_studio_project):
                        with self.assertRaisesRegex(ValueError, "Story removed native .*Archive/ArchiveStatue"):
                            operation(smaller, restored)

    def test_stationary_ego_without_camera_cues_survives_story_sync_and_save(self):
        from adventure_studio.studio_sequences import author_room_camera_plan

        story = (EXAMPLES / "mini_story.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        self.assertEqual(parse_document(raw).rooms[0].demo_walk_to_x, 540)
        stationary = author_room_camera_plan(raw, "Harbor", 60, 100, "",
                                             stationary_actor=True)
        self.assertIsNone(parse_document(stationary).rooms[0].demo_walk_to_x)
        self.assertFalse(parse_document(stationary).rooms[0].camera_cues)
        self.assertEqual(compose_story_project(story, stationary), stationary)
        saved = canonical_studio_project(story, stationary)
        self.assertIsNone(json.loads(saved)["native"]["room_overrides"]["Harbor"]["demo_walk_to_x"])
        restored_story, restored = parse_studio_project(saved)
        self.assertEqual(restored, stationary)
        self.assertEqual(canonical_studio_project(restored_story, restored), saved)
        edited = json.loads(restored_story)
        edited["story"]["chapters"][0]["title"] += " II"
        self.assertEqual(compose_story_project(json.dumps(edited), restored), stationary)

        # A generated room without a stationary override keeps its demo walk.
        self.assertEqual(compose_story_project(story, raw), raw)
        self.assertEqual(parse_document(compose_story_project(story, raw)).rooms[0].demo_walk_to_x, 540)

    def test_studio_music_binding_requires_embedded_midi_on_save_and_load(self):
        story = (EXAMPLES / "mini_story.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        with TemporaryDirectory() as temporary:
            theme = Path(temporary) / "theme.mid"
            theme.write_bytes(original_midi_theme())
            raw = import_room_music(raw, "Harbor", "HarborTheme", str(theme))
            saved = canonical_studio_project(story, raw)
            self.assertEqual(parse_studio_project(saved)[1], raw)
            broken = json.loads(saved)
            del broken["native"]["music_assets"]
            with self.assertRaisesRegex(ValueError, "Missing Studio music asset: Harbor/HarborTheme"):
                parse_studio_project(json.dumps(broken))
            native = parse_document(raw)
            external = canonical_json(replace(native, music_assets=()))
            # Standalone native documents may refer to precompiled resources.
            self.assertEqual(parse_document(external).rooms[0].music_id, "HarborTheme")
            with self.assertRaisesRegex(ValueError, "Missing Studio music asset: Harbor/HarborTheme"):
                canonical_studio_project(story, external)

    def test_lighthouse_authored_base_object_images_survive_story_sync_and_export(self):
        from adventure_studio.studio_sequences import import_object_base_image

        story = (EXAMPLES / "lighthouse_story.json").read_text(encoding="utf-8")
        raw = compose_story_project(story)
        original = parse_document(raw)
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            expected = {}
            for room_id, object_id in (("LanternRoom", "LightSwitch"), ("Workshop", "Wire")):
                room = next(r for r in original.rooms if r.name == room_id)
                hotspot = next(h for h in room.hotspots if h.id == object_id)
                size = (hotspot.width, hotspot.height)
                image = Image.new("RGB", size, room.palette[2])
                image.putpixel((0, 0), room.palette[3])
                path = root / f"{object_id}.png"
                image.save(path)
                raw = import_object_base_image(raw, room_id, object_id, str(path))
                expected[object_id] = image.tobytes()
                for bad in (Image.new("RGB", (size[0] + 1, size[1]), room.palette[2]),
                            Image.new("RGBA", size, (*room.palette[2], 0))):
                    invalid = root / "invalid.png"
                    bad.save(invalid)
                    with self.assertRaises(ValueError):
                        import_object_base_image(raw, room_id, object_id, str(invalid))
            document = parse_document(raw)
            self.assertEqual(compose_story_project(story, raw), raw)
            saved = canonical_studio_project(story, raw)
            restored_story, restored = parse_studio_project(saved)
            self.assertEqual(parse_document(restored), document)
            edited = json.loads(restored_story)
            edited["story"]["chapters"][0]["title"] += " II"
            self.assertEqual(compose_story_project(json.dumps(edited), restored), raw)
            resources = root / "resources"
            export_document(document, resources)
            for room in document.rooms:
                for hotspot in room.hotspots:
                    if hotspot.id not in expected:
                        continue
                    self.assertTrue(hotspot.authored_sprite)
                    prior = next(h for r in original.rooms if r.name == room.name
                                 for h in r.hotspots if h.id == hotspot.id)
                    self.assertEqual(replace(hotspot, sprite_pixels=prior.sprite_pixels,
                                             authored_sprite=False), prior)
                    with Image.open(resources / f"{hotspot.id}.bmp") as image:
                        self.assertEqual(image.convert("RGB").tobytes(), expected[hotspot.id])
                    if hotspot.pickup:
                        with Image.open(resources / f"Inv_{hotspot.id}.bmp") as icon:
                            x = (icon.width - hotspot.width) // 2
                            self.assertEqual(icon.convert("RGB").crop(
                                (x, 0, x + hotspot.width, hotspot.height)).tobytes(), expected[hotspot.id])
            edited["story"]["items"] = [i for i in edited["story"]["items"]
                                        if i["id"] != "LightSwitch"]
            edited["story"]["placements"] = [p for p in edited["story"]["placements"]
                                             if p["item_id"] != "LightSwitch"]
            with self.assertRaisesRegex(ValueError, "Story removed native IM01 target: LanternRoom/LightSwitch"):
                compose_story_project(json.dumps(edited), restored)

    def test_story_cannot_silently_remove_room_music_binding(self):
        story = (EXAMPLES / "mini_story_chain.json").read_text(encoding="utf-8")
        smaller = (EXAMPLES / "mini_story.json").read_text(encoding="utf-8")
        with TemporaryDirectory() as temporary:
            theme = Path(temporary) / "theme.mid"
            theme.write_bytes(original_midi_theme())
            raw = import_room_music(compose_story_project(story), "Archive", "ArchiveTheme", str(theme))
            _, restored = parse_studio_project(canonical_studio_project(story, raw))
            with self.assertRaisesRegex(ValueError, "Story removed room with authored music"):
                compose_story_project(smaller, restored)

    def test_legacy_empty_native_layer_keeps_default_voice_language(self):
        story = canonical_story_json(parse_story_document(
            (EXAMPLES / "mini_story.json").read_text(encoding="utf-8")))
        saved = canonical_studio_project(story)
        self.assertEqual(json.loads(saved)["native"], {})
        restored_story, restored = parse_studio_project(saved)
        self.assertEqual(restored_story, story)
        self.assertEqual(parse_document(restored).default_voice_language, "en")
        self.assertEqual(canonical_studio_project(restored_story, restored), saved)


if __name__ == "__main__":
    unittest.main()
