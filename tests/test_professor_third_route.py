"""PF06: extend the existing Professor project via normal Studio authoring."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adventure_studio.scumm_assets import scummc_room_source
from adventure_studio.scumm_bootstrap import inject_interaction_sequences
from adventure_studio.scumm_project import PickupObjectStep, export_document, parse_document
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import (
    append_selected_sequence_step, append_sequence_step, author_use_rule, bind_use_sequence,
    compose_story_project, duplicate_sequence_variant, replace_sequence_step, sequence_choices,
    set_sequence_condition,
)
from examples.build_professor import EXAMPLE, author_project


def extend_professor(saved):
    story, raw = parse_studio_project(saved)
    # The existing album/photo and archive routes keep their knowledge and outcomes.
    raw = bind_use_sequence(raw, "Cafe|Witness|Use", "Office::Photo")
    raw = append_selected_sequence_step(raw, "Cafe|Witness|Use|item:Office::Photo",
                                       "Spielvariable setzen", None, None, "var:LabLead", 1)
    raw = append_selected_sequence_step(raw, "Archive|DoorLocalCompareArchive|Use",
                                       "Spielvariable setzen", None, None, "var:LabLead", 1)
    raw = author_use_rule(raw, "Cafe", "Witness", "Office::Notebook",
                          "Ich zeige das Notizbuch.", source_item_id="Office::Notebook")
    raw = append_sequence_step(raw, "Cafe", "Witness", "Use",
                               "Spielvariable setzen", None, None, "var:NotebookHint", 1,
                               use_item_id="Office::Notebook")

    photo_reply = "Cafe|Witness|TalkTo|var:WitnessHint|1"
    raw = duplicate_sequence_variant(raw, photo_reply, "var:NotebookHint", 1,
                                     second_target="var:WitnessHint", second_value=1,
                                     second_operator="!=", join="and")
    notebook_reply, = (identity for _, identity in sequence_choices(raw)
                       if identity.startswith("Cafe|Witness|TalkTo|var:NotebookHint|"))
    raw = replace_sequence_step(raw, notebook_reply, 0, "Gesprochene Zeile",
                                "SpeakerWitness", None, None, None,
                                subtitle="Das Notizbuch weist mir den Weg ins Labor.")
    raw = append_selected_sequence_step(raw, notebook_reply, "Spielvariable setzen",
                                       None, None, "var:LabLead", 2)

    old_exit = "Cafe|Door3|WalkTo|var:ArchiveHint|1|==|or|var:WitnessHint|==|1"
    raw = set_sequence_condition(raw, old_exit, "var:LabLead", 1)
    raw = duplicate_sequence_variant(raw, "Cafe|Door3|WalkTo|var:LabLead|1", "var:LabLead", 2)
    raw = replace_sequence_step(raw, "Cafe|Door3|WalkTo|var:LabLead|2", 0,
                                "Gesprochene Zeile", None, None, None, None,
                                subtitle="Jetzt kenne ich den Zugang aus dem Notizbuch.")
    return canonical_studio_project(story, raw)


def author_pf06(directory):
    base = author_project(EXAMPLE.read_text(encoding="utf-8"), directory)
    saved = extend_professor(base)
    story, raw = parse_studio_project(saved)
    native = compose_story_project(story, raw)
    (directory / "professor-pf06.studio.json").write_text(saved, encoding="utf-8")
    (directory / "story.json").write_text(story, encoding="utf-8")
    (directory / "project.json").write_text(native, encoding="utf-8")
    export_document(parse_document(native), directory / "resources")


class ProfessorThirdRouteTests(unittest.TestCase):
    def test_existing_project_accepts_a_third_route_and_reopens(self):
        with TemporaryDirectory() as temporary:
            base = author_project(EXAMPLE.read_text(encoding="utf-8"), Path(temporary))
        extended = extend_professor(base)
        old_story, old_native = parse_studio_project(base)
        story, raw = parse_studio_project(extended)
        self.assertEqual(story, old_story)
        self.assertEqual(canonical_studio_project(story, compose_story_project(story, raw)), extended)
        document = parse_document(raw)
        cafe = next(room for room in document.rooms if room.name == "Cafe")
        witness_rules = [rule for rule in cafe.use_rules if rule.target_id == "Witness"]
        self.assertEqual({rule.item_id for rule in witness_rules}, {"Office::Photo", "Office::Notebook"})
        self.assertFalse(any(rule.consume_item for rule in witness_rules))
        dialogue = [item for item in document.interaction_sequences
                    if (item.room, item.hotspot_id, item.verb) == ("Cafe", "Witness", "TalkTo")]
        self.assertEqual({item.condition_variable for item in dialogue}, {"WitnessHint", "NotebookHint"})
        self.assertTrue(all(PickupObjectStep("Archive::LabPass") in item.steps for item in dialogue))
        exit_branches = [item for item in document.interaction_sequences
                         if (item.room, item.hotspot_id, item.verb) == ("Cafe", "Door3", "WalkTo")]
        self.assertEqual({item.condition_state for item in exit_branches}, {1, 2})
        self.assertTrue(all(item.requires_inventory == ("Archive::LabPass",) for item in exit_branches))
        source = inject_interaction_sequences(scummc_room_source(cafe), cafe.name,
                                              document.interaction_sequences, document.actors,
                                              document.costumes, cafe)
        door = source.split("object Door3 {", 1)[1].split("    object ", 1)[0]
        self.assertLess(door.index("ASGameVar_LabLead == 2"), door.index("startRoom(Labor);"))
        self.assertEqual(door.count("startRoom(Labor);"), 1)
        self.assertEqual([item for item in document.interaction_sequences if item.room == "Labor"],
                         [item for item in parse_document(old_native).interaction_sequences
                          if item.room == "Labor"])
