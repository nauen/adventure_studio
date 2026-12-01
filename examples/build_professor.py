"""Author PF01–PF05 with the regular combined Studio project and PNG imports."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw

from adventure_studio.scumm_project import export_document, parse_document
from adventure_studio.studio_actors import create_costume, move_actor, set_actor_costume, set_actor_talk_target
from adventure_studio.studio_project import canonical_studio_project, parse_studio_project
from adventure_studio.studio_sequences import compose_story_project, import_room_background, author_room_camera_plan, author_use_rule, append_sequence_step, append_selected_sequence_step, author_exit_position, set_sequence_condition, set_sequence_inventory_requirements

EXAMPLE = Path(__file__).with_name("professor_story.json")


def author_project(story: str, directory: Path) -> str:
    directory.mkdir(parents=True, exist_ok=True)
    raw = compose_story_project(story)
    has_pass = any(h.id == "LabPass" and h.pickup for room in parse_document(raw).rooms
                   if room.name == "Archive" for h in room.hotspots)
    office = Image.new("RGB", (320, 200), (70, 130, 190))
    draw = ImageDraw.Draw(office)
    draw.rectangle((0, 144, 319, 199), fill=(91, 77, 65))
    draw.rectangle((8, 48, 80, 133), fill=(112, 82, 61))
    for y in (58, 84, 110):
        draw.rectangle((12, y, 76, y + 3), fill=(179, 147, 103))
        for x in range(16, 68, 11):
            draw.rectangle((x, y + 4, x + 7, y + 18), fill=(97, 112, 137))
    draw.rectangle((98, 120, 139, 138), fill=(100, 72, 54))
    draw.rectangle((275, 60, 310, 106), fill=(100, 95, 85))
    archive = Image.new("RGB", (320, 200), (120, 70, 180))
    draw = ImageDraw.Draw(archive)
    draw.rectangle((0, 144, 319, 199), fill=(92, 82, 74))
    for x in (20, 85, 200, 265):
        draw.rectangle((x, 50, x + 35, 136), fill=(103, 76, 62))
        for y in (65, 88, 111):
            draw.rectangle((x + 4, y, x + 31, y + 4), fill=(185, 157, 125))
    for room, image in (("Office", office), ("Archive", archive)):
        path = directory / (room.lower() + ".png")
        image.save(path)
        raw = import_room_background(raw, room, str(path))
        raw = author_room_camera_plan(raw, room, 60, 100, "follow_ego", True)
    assistant = Image.new("RGBA", (32, 48), (0, 0, 0, 0))
    draw = ImageDraw.Draw(assistant)
    draw.rectangle((7, 3, 24, 19), fill=(65, 53, 49, 255))
    draw.rectangle((10, 9, 21, 18), fill=(215, 164, 120, 255))
    draw.rectangle((4, 19, 27, 38), fill=(195, 40, 45, 255))
    draw.rectangle((2, 22, 5, 35), fill=(195, 40, 45, 255))
    draw.rectangle((26, 22, 29, 35), fill=(195, 40, 45, 255))
    draw.rectangle((14, 19, 17, 26), fill=(230, 219, 190, 255))
    draw.rectangle((8, 39, 14, 47), fill=(43, 48, 64, 255))
    draw.rectangle((18, 39, 24, 47), fill=(43, 48, 64, 255))
    path = directory / "assistant.png"
    assistant.save(path)
    raw = create_costume(raw, str(path), "AssistantCoat")
    raw = set_actor_costume(raw, "SpeakerAssistant", "AssistantCoat")
    raw = move_actor(raw, "SpeakerAssistant", "Office", 160, 130, "W")
    raw = set_actor_talk_target(raw, "SpeakerAssistant", "Office", "Assistant")
    if any(actor.id == "SpeakerArchivist" for actor in parse_document(raw).actors):
        archivist = assistant.copy()
        draw = ImageDraw.Draw(archivist)
        draw.rectangle((4, 19, 27, 38), fill=(105, 155, 215, 255))
        draw.rectangle((2, 22, 5, 35), fill=(105, 155, 215, 255))
        draw.rectangle((26, 22, 29, 35), fill=(105, 155, 215, 255))
        path = directory / "archivist.png"
        archivist.save(path)
        raw = create_costume(raw, str(path), "ArchivistCoat")
        raw = set_actor_costume(raw, "SpeakerArchivist", "ArchivistCoat")
        raw = move_actor(raw, "SpeakerArchivist", "Archive", 200, 130, "W")
        raw = set_actor_talk_target(raw, "SpeakerArchivist", "Archive", "Archivist")
        raw = append_sequence_step(raw, "Archive", "DoorLocalCompareArchive", "Use",
                                   "Spielvariable setzen", None, None, "var:ArchiveHint", 1)
        raw = append_sequence_step(raw, "Archive", "Archivist", "TalkTo",
                                   "Gesprochene Zeile", "SpeakerArchivist", None, None, None,
                                   subtitle="Die Akten fuehren ins Labor.",
                                   condition_target="var:ArchiveHint", condition_state=1)
    if any(room.name == "Cafe" for room in parse_document(raw).rooms):
        cafe = Image.new("RGB", (320, 200), (45, 100, 110))
        draw = ImageDraw.Draw(cafe)
        draw.rectangle((0, 144, 319, 199), fill=(97, 77, 65))
        draw.rectangle((15, 58, 90, 130), fill=(120, 87, 67))
        draw.rectangle((22, 65, 83, 91), fill=(190, 160, 115))
        draw.rectangle((210, 115, 289, 123), fill=(147, 104, 67))
        draw.rectangle((220, 124, 226, 144), fill=(85, 66, 52))
        draw.rectangle((273, 124, 279, 144), fill=(85, 66, 52))
        path = directory / "cafe.png"
        cafe.save(path)
        raw = import_room_background(raw, "Cafe", str(path))
        raw = author_room_camera_plan(raw, "Cafe", 60, 100, "follow_ego", True)
        witness = assistant.copy()
        draw = ImageDraw.Draw(witness)
        draw.rectangle((4, 19, 27, 38), fill=(50, 165, 190, 255))
        draw.rectangle((2, 22, 5, 35), fill=(50, 165, 190, 255))
        draw.rectangle((26, 22, 29, 35), fill=(50, 165, 190, 255))
        path = directory / "witness.png"
        witness.save(path)
        raw = create_costume(raw, str(path), "WitnessCoat")
        raw = set_actor_costume(raw, "SpeakerWitness", "WitnessCoat")
        raw = move_actor(raw, "SpeakerWitness", "Cafe", 160, 130, "W")
        raw = set_actor_talk_target(raw, "SpeakerWitness", "Cafe", "Witness")
        raw = author_use_rule(raw, "Cafe", "Witness", "Office::Photo", "Ich zeige das Foto.")
        raw = append_sequence_step(raw, "Cafe", "Witness", "Use",
                                   "Spielvariable setzen", None, None, "var:WitnessHint", 1)
        raw = append_selected_sequence_step(raw, "Cafe|Witness|Use",
                                   "Gesprochene Zeile", "SpeakerWitness", None, None, None,
                                   subtitle="Das ist der Professor. Er ist im Labor.")
        raw = append_sequence_step(raw, "Cafe", "Witness", "TalkTo",
                                   "Gesprochene Zeile", "SpeakerWitness", None, None, None,
                                   subtitle=("Das Labor ist sein Versteck. Mit dem Passierschein kommst du hinein."
                                             if has_pass else "Das Labor ist sein Versteck."),
                                   condition_target="var:WitnessHint", condition_state=1)
    if has_pass:
        raw = append_selected_sequence_step(raw, "Cafe|Witness|TalkTo|var:WitnessHint|1",
                                   "Gegenstand aufnehmen", None, None, "Archive::LabPass", None)
    if any(room.name == "Labor" for room in parse_document(raw).rooms):
        laboratory = Image.new("RGB", (320, 200), (110, 145, 100))
        draw = ImageDraw.Draw(laboratory)
        draw.rectangle((0, 144, 319, 199), fill=(66, 75, 72))
        draw.rectangle((30, 42, 94, 130), fill=(68, 87, 85))
        draw.rectangle((38, 51, 86, 85), fill=(130, 205, 185))
        draw.rectangle((195, 106, 305, 126), fill=(105, 117, 110))
        draw.rectangle((200, 127, 207, 144), fill=(65, 75, 75))
        draw.rectangle((293, 127, 300, 144), fill=(65, 75, 75))
        # Each covered decision terminal reveals its own consequence color
        # only when its native object state changes to zero.
        draw.rectangle((184, 64, 199, 79), fill=(40, 210, 115))
        draw.rectangle((280, 64, 295, 79), fill=(210, 85, 145))
        path = directory / "labor.png"
        laboratory.save(path)
        raw = import_room_background(raw, "Labor", str(path))
        raw = author_room_camera_plan(raw, "Labor", 60, 100, "follow_ego", True)
        raw = author_exit_position(raw, "Cafe", "Door3", 280, 100, arrival_position=(80, 104))
        raw = append_sequence_step(raw, "Cafe", "Door3", "WalkTo",
                                   "Gesprochene Zeile", None, None, None, None,
                                   subtitle="Ich kenne den Ort.",
                                   condition_target="var:ArchiveHint", condition_state=1)
        raw = set_sequence_condition(raw, "Cafe|Door3|WalkTo|var:ArchiveHint|1",
                                     "var:ArchiveHint", 1, second_target="var:WitnessHint",
                                     second_value=1, join="or")
        if has_pass:
            raw = set_sequence_inventory_requirements(raw,
                "Cafe|Door3|WalkTo|var:ArchiveHint|1|==|or|var:WitnessHint|==|1", ["Archive::LabPass"])
        actor_ids = {a.id for a in parse_document(raw).actors}
        if "SpeakerProfessor" in actor_ids:
            professor = assistant.copy()
            draw = ImageDraw.Draw(professor)
            draw.rectangle((4, 19, 27, 38), fill=(210, 180, 65, 255))
            draw.rectangle((2, 22, 5, 35), fill=(210, 180, 65, 255))
            draw.rectangle((26, 22, 29, 35), fill=(210, 180, 65, 255))
            draw.rectangle((7, 3, 24, 8), fill=(200, 202, 205, 255))
            draw.rectangle((10, 12, 14, 14), fill=(43, 48, 64, 255))
            draw.rectangle((17, 12, 21, 14), fill=(43, 48, 64, 255))
            path = directory / "professor.png"
            professor.save(path)
            raw = create_costume(raw, str(path), "ProfessorCoat")
        # Story characters are scene-local. The laboratory assistant shares
        # the office costume but owns a distinct room-local dialogue binding.
        for target, costume, x, knowledge, reply, learned in (
                ("Professor", "ProfessorCoat", 165, "ProfessorBriefed",
                 "Diese Notizen belegen meine Entdeckung.",
                 "Die Forschung kann vielen Menschen helfen."),
                ("LabAssistant", "AssistantCoat", 245, "AssistantBriefed",
                 "Das Notizbuch nennt auch die Risiken.",
                 "Wir muessen einen Missbrauch verhindern.")):
            actor_id = "Speaker" + target
            if actor_id not in actor_ids:
                continue
            raw = set_actor_costume(raw, actor_id, costume)
            raw = move_actor(raw, actor_id, "Labor", x, 130, "W")
            raw = set_actor_talk_target(raw, actor_id, "Labor", target)
            raw = author_use_rule(raw, "Labor", target, "Office::Notebook",
                                  "Ich zeige das Notizbuch.")
            raw = append_sequence_step(raw, "Labor", target, "Use",
                                       "Spielvariable setzen", None, None, "var:" + knowledge, 1)
            raw = append_selected_sequence_step(raw, f"Labor|{target}|Use",
                                       "Gesprochene Zeile", actor_id, None, None, None,
                                       subtitle=reply)
            raw = append_sequence_step(raw, "Labor", target, "TalkTo",
                                       "Gesprochene Zeile", actor_id, None, None, None,
                                       subtitle=learned, condition_target="var:" + knowledge,
                                       condition_state=1)
        lab_targets = {h.id for r in parse_document(raw).rooms if r.name == "Labor" for h in r.hotspots}
        for target, choice, speaker, message in (
                ("PublishResearch", 1, "SpeakerProfessor", "Die Forschung ist jetzt oeffentlich."),
                ("ProtectResearch", 2, "SpeakerLabAssistant", "Die Forschung bleibt unter Verschluss.")):
            if target not in lab_targets:
                continue
            raw = append_sequence_step(raw, "Labor", target, "Push",
                                       "Spielvariable setzen", None, None, "var:PublicationDecision", choice,
                                       condition_target="var:ProfessorBriefed", condition_state=1)
            raw = set_sequence_condition(raw, f"Labor|{target}|Push|var:ProfessorBriefed|1",
                                         "var:ProfessorBriefed", 1, second_target="var:AssistantBriefed",
                                         second_value=1, join="and")
            identity = f"Labor|{target}|Push|var:ProfessorBriefed|1|==|and|var:AssistantBriefed|==|1"
            raw = append_selected_sequence_step(raw, identity, "Objektzustand setzen",
                                                None, None, target, 0)
            raw = append_selected_sequence_step(raw, identity, "Gesprochene Zeile",
                                                speaker, None, None, None, subtitle=message)
            raw = append_selected_sequence_step(raw, identity, "Spiel beenden", None, None, None, None)
    return canonical_studio_project(story, raw)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: PYTHONPATH=src python examples/build_professor.py OUTPUT_DIRECTORY")
    directory = Path(sys.argv[1])
    path = directory / "professor.studio.json"
    path.write_text(author_project(EXAMPLE.read_text(encoding="utf-8"), directory), encoding="utf-8")
    story, native = parse_studio_project(path.read_text(encoding="utf-8"))
    native = compose_story_project(story, native)
    (directory / "story.json").write_text(story, encoding="utf-8")
    (directory / "project.json").write_text(native, encoding="utf-8")
    export_document(parse_document(native), directory / "resources")
    print(path)


if __name__ == "__main__":
    main()
