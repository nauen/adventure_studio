"""A deterministic acceptance slice for Professor's optional notebook dialogue."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from examples.build_professor import EXAMPLE, author_project
from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.story_ai import preview_ai_response, propose_story_change, review_combined_proposal, revise_proposed_dialogue
from adventure_studio.story_document import parse_story_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_service import accept_proposal
from adventure_studio.studio_sequences import compose_story_project, import_room_background


REQUEST = "Die Assistentin soll bei vorhandenem Notizbuch eine Frage zum Laboreinlass beantworten."
CHOICE = "AskLabEntry"
NODE = "LabEntryHint"
MODEL_TEXT = "Vergleichen Sie die Nummer im Notizbuch mit der Archivkarte."
REVIEWED_TEXT = "Vergleichen Sie die Nummer auf Seite drei mit der Archivkarte."


def operations(text=MODEL_TEXT, item="Notebook"):
    return json.dumps({"operations": [
        {"op": "put", "kind": "dialogue_node", "entity": {
            "id": NODE, "dialogue_id": "AssistantTalk", "speaker_id": "Assistant",
            "text": text, "face_direction": "W"}},
        {"op": "put", "kind": "dialogue_choice", "entity": {
            "id": CHOICE, "node_id": "Greeting", "text": "Wie komme ich ins Labor?",
            "next_node_id": NODE, "requires_inventory": [item]}},
    ]}, ensure_ascii=False)


class ProfessorAiReviewPath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            cls.story, cls.native = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))

    def test_preview_is_not_applied_and_only_revalidated_edit_is_saved(self):
        requests = []
        def fixed_response(_system, payload):
            requests.append(json.loads(payload)["request"])
            return operations()

        pending = propose_story_change(self.story, REQUEST, fixed_response)
        self.assertEqual(requests, [REQUEST])
        unchanged, _ = parse_studio_project(canonical_studio_project(self.story, self.native))
        self.assertNotIn(CHOICE, {row.id for row in parse_story_document(unchanged).dialogue_choices})
        self.assertIn(MODEL_TEXT, pending.edit.story_json)
        stale_base = accept_proposal(self.story, preview_ai_response(self.story, operations(REVIEWED_TEXT)))
        with self.assertRaisesRegex(ValueError, "changed since preview"):
            accept_proposal(stale_base, pending)

        saved = canonical_studio_project(stale_base, self.native)
        reviewed_story, reviewed_native = parse_studio_project(saved)
        before = parse_story_document(self.story)
        after = parse_story_document(reviewed_story)
        choice = next(row for row in after.dialogue_choices if row.id == CHOICE)
        self.assertEqual((choice.node_id, choice.next_node_id, choice.requires_inventory),
                         ("Greeting", NODE, ("Notebook",)))
        self.assertEqual(next(row.text for row in after.dialogue_nodes if row.id == NODE), REVIEWED_TEXT)
        self.assertEqual(tuple(row for row in after.dialogue_choices if row.id != CHOICE), before.dialogue_choices)
        baseline = parse_document(self.native)
        composed = parse_document(compose_story_project(reviewed_story, reviewed_native))
        self.assertEqual(composed.actors, baseline.actors)
        self.assertEqual(composed.costumes, baseline.costumes)
        old_office = next(room for room in baseline.rooms if room.name == "Office")
        new_office = next(room for room in composed.rooms if room.name == "Office")
        self.assertTrue(old_office.authored_background)
        self.assertEqual((new_office.pixels, new_office.palette), (old_office.pixels, old_office.palette))
        self.assertNotIn(MODEL_TEXT, reviewed_story)

    def test_author_inventory_layout_changed_during_review_survives_accept_and_export(self):
        # The pending provider result owns only Story edits, never a cached
        # snapshot of the native settings changed elsewhere by the author.
        pending = preview_ai_response(self.story, operations())
        revised = revise_proposed_dialogue(pending, NODE, REVIEWED_TEXT)
        project = json.loads(canonical_studio_project(self.story, self.native))
        project["native"]["inventory_layout"] = [2, 2]
        current_story, current_native = parse_studio_project(json.dumps(project))
        self.assertIn(REVIEWED_TEXT, review_combined_proposal(revised, current_native))
        accepted = accept_proposal(current_story, revised)
        reopened_story, reopened_native = parse_studio_project(canonical_studio_project(accepted, current_native))
        exported = parse_document(compose_story_project(reopened_story, reopened_native))
        self.assertEqual(exported.inventory_layout, (2, 2))
        self.assertEqual(exported.actors, parse_document(current_native).actors)
        self.assertIn(REVIEWED_TEXT, reopened_story)
        self.assertNotIn(MODEL_TEXT, reopened_story)

    def test_provider_cannot_reference_absent_inventory(self):
        with self.assertRaises(ValueError):
            preview_ai_response(self.story, operations(item="InventedNotebook"))

    def test_story_solver_alone_cannot_validate_removing_native_route_item(self):
        proposal = propose_story_change(
            self.story, "Entferne das Foto.",
            lambda *_: json.dumps({"operations": [
                {"op": "delete", "kind": "placement", "id": "Photo"},
                {"op": "delete", "kind": "item", "id": "Photo"},
            ]}),
        )
        self.assertTrue(proposal.edit.report.playable_path)
        # A story-only route is still possible, but the authored Witness
        # alternative in this combined project depends on the photo.
        with self.assertRaisesRegex(ValueError, "Photo|authored Use"):
            compose_story_project(proposal.edit.story_json, self.native)

    def test_hash_without_uploaded_background_cannot_be_accepted_as_playable(self):
        # A model may name a syntactically valid reference without creating
        # any asset bytes. Do not silently substitute the current backdrop.
        pending = preview_ai_response(self.story, json.dumps({"operations": [
            {"op": "put", "kind": "asset", "entity": {
                "id": "OfficeNight", "target_kind": "scene", "target_id": "Office",
                "asset_kind": "background", "source_id": "OfficeNightPNG", "digest": "a" * 64,
            }},
        ]}))
        self.assertTrue(pending.edit.report.playable_path)
        self.assertIn("OfficeNight", pending.edit.report.export_warning)
        with self.assertRaisesRegex(ValueError, "asset references"):
            review_combined_proposal(pending, self.native)
        _, reopened_native = parse_studio_project(canonical_studio_project(self.story, self.native))
        self.assertEqual(parse_document(reopened_native).rooms, parse_document(self.native).rooms)
        self.assertFalse(parse_story_document(self.story).assets)

    def test_real_background_fixture_has_only_the_intended_visual_change(self):
        from PIL import Image, ImageChops

        baseline = parse_document(self.native)
        office = next(room for room in baseline.rooms if room.name == "Office")
        size = (office.geometry.room_width, office.geometry.room_height)
        colors = tuple(bytes(color) for color in office.palette)
        original = Image.frombytes("RGB", size, b"".join(colors[i] for i in office.pixels))
        candidate = original.copy()
        rectangle = (16, 8, 48, 40)
        new_color = (25, 29, 68)
        self.assertNotEqual(original.getpixel((16, 8)), new_color)
        candidate.paste(new_color, rectangle)
        with tempfile.TemporaryDirectory() as work:
            png = Path(work) / "OfficeNight.png"
            candidate.save(png)
            digest = sha256(png.read_bytes()).hexdigest()
            # This calls the same importer as the existing room form, on
            # a separate draft so it cannot change the author's saved room.
            imported = import_room_background(self.native, "Office", str(png))
            # Simulate another normal edit while the candidate is pending.
            # Applying the cached whole draft would silently revert it.
            current = json.loads(self.native)
            current["inventory_layout"] = [2, 2]
            current = json.dumps(current)
            rebased = parse_document(import_room_background(current, "Office", str(png)))
            self.assertNotEqual(parse_document(imported).inventory_layout, (2, 2))
            self.assertEqual(rebased.inventory_layout, (2, 2))
            self.assertEqual(rebased.rooms, parse_document(imported).rooms)
            # The same display name (even the same temporary path) does not
            # identify the content that was previewed and approved by the author.
            substituted = original.copy()
            substituted.paste((72, 81, 102), rectangle)
            substituted.save(png)
            self.assertNotEqual(sha256(png.read_bytes()).hexdigest(), digest)
            other_draft = import_room_background(self.native, "Office", str(png))
        self.assertNotEqual(imported, other_draft)
        self.assertEqual(parse_document(self.native), baseline)
        after = parse_document(compose_story_project(self.story, imported))
        rendered = next(room for room in after.rooms if room.name == "Office")
        palette = tuple(bytes(color) for color in rendered.palette)
        reproduced = Image.frombytes("RGB", size, b"".join(palette[i] for i in rendered.pixels))
        self.assertIsNone(ImageChops.difference(candidate, reproduced).getbbox())
        self.assertEqual(ImageChops.difference(original, reproduced).getbbox(), rectangle)
        self.assertEqual(rendered.geometry, office.geometry)
        self.assertEqual((rendered.walkboxes, rendered.hotspots, rendered.zplanes),
                         (office.walkboxes, office.hotspots, office.zplanes))
        self.assertEqual(after.actors, baseline.actors)
        self.assertEqual([x for x in after.rooms if x.name != "Office"],
                         [x for x in baseline.rooms if x.name != "Office"])
        with tempfile.TemporaryDirectory() as work:
            old_sources, new_sources = (Path(work) / name for name in ("before", "after"))
            export_document(baseline, old_sources)
            export_document(after, new_sources)
            names = {path.name for path in old_sources.iterdir()}
            self.assertEqual(names, {path.name for path in new_sources.iterdir()})
            changed = {name for name in names
                       if (old_sources / name).read_bytes() != (new_sources / name).read_bytes()}
            self.assertIn("Office.bmp", changed)
            self.assertTrue(all(name.endswith(".bmp") for name in changed), changed)
            # Indexed sprites inherit the room palette, so their files can
            # change even if pixels and transparent positions stay identical.
            for name in sorted(changed):
                with Image.open(old_sources / name) as old, Image.open(new_sources / name) as new:
                    expected_bitmap = candidate if name == "Office.bmp" else old.convert("RGB")
                    self.assertIsNone(ImageChops.difference(expected_bitmap, new.convert("RGB")).getbbox(),
                                      name)
                    if name != "Office.bmp" and old.mode == new.mode == "P":
                        self.assertEqual(bytes(index == 0 for index in old.tobytes()),
                                         bytes(index == 0 for index in new.tobytes()), name)
        pending = preview_ai_response(self.story, json.dumps({"operations": [
            {"op": "put", "kind": "asset", "entity": {
                "id": "OfficeNight", "target_kind": "scene", "target_id": "Office",
                "asset_kind": "background", "source_id": "OfficeNightPNG", "digest": digest,
            }},
        ]}))
        # Exact source bytes exist, but the AI-review/export path still has
        # no audited binding from AssetRef to those uploaded contents.
        with self.assertRaisesRegex(ValueError, "asset references"):
            review_combined_proposal(pending, imported)
        self.assertFalse(parse_story_document(self.story).assets)

    def test_preview_names_visible_dialogue_changes_and_checks_native_project(self):
        proposal = preview_ai_response(self.story, operations())
        text = review_combined_proposal(proposal, self.native)
        for expected in ("Assistentin", "Notizbuch", "Wie komme ich ins Labor?", MODEL_TEXT):
            self.assertIn(expected, text)
        self.assertNotIn(CHOICE, {row.id for row in parse_story_document(self.story).dialogue_choices})
        broken = preview_ai_response(self.story, json.dumps({"operations": [
            {"op": "delete", "kind": "placement", "id": "Photo"},
            {"op": "delete", "kind": "item", "id": "Photo"},
        ]}))
        with self.assertRaisesRegex(ValueError, "Photo|authored Use"):
            review_combined_proposal(broken, self.native)

    def test_author_can_revise_one_pending_dialogue_without_applying_it(self):
        proposal = preview_ai_response(self.story, operations())
        revised = revise_proposed_dialogue(proposal, NODE, REVIEWED_TEXT)
        self.assertEqual(revised.base_json, proposal.base_json)
        self.assertIn(REVIEWED_TEXT, review_combined_proposal(revised, self.native))
        self.assertNotIn(MODEL_TEXT, revised.edit.story_json)
        self.assertIn(MODEL_TEXT, proposal.edit.story_json)
        expected = preview_ai_response(self.story, operations(REVIEWED_TEXT))
        self.assertEqual(revised.edit.story_json, expected.edit.story_json)
        with self.assertRaisesRegex(ValueError, "enthaltene Dialogzeile"):
            revise_proposed_dialogue(proposal, "Greeting", REVIEWED_TEXT)
        with self.assertRaisesRegex(ValueError, "nicht leer"):
            revise_proposed_dialogue(proposal, NODE, " ")
