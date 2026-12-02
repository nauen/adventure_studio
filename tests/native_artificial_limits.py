"""Build real games and replay larger authoring cases through existing native probes."""
from dataclasses import replace
from pathlib import Path
import json
import os
import subprocess
import sys
import time

from PIL import ImageGrab
from adventure_studio.scumm_dialogue_probe import color_mask, _run
from adventure_studio.scumm_launch import close_rgb
from adventure_studio.scumm_project import export_document, canonical_json, parse_document
from adventure_studio.story import Chapter, Character, Dialogue, DialogueNode, DialogueChoice, Item, Placement
from adventure_studio.story_document import canonical_story_json, parse_story_document
from adventure_studio.story_to_scumm import compile_story_to_scumm

BASE = Path(__file__).resolve().parents[1] / "examples/mini_story.json"


def export_story(story, directory):
    directory.mkdir(parents=True, exist_ok=True)
    raw = canonical_story_json(story)
    game = parse_document(canonical_json(compile_story_to_scumm(parse_story_document(raw))))
    (directory / "story.json").write_text(raw, encoding="utf-8")
    (directory / "project.json").write_text(canonical_json(game), encoding="utf-8")
    export_document(game, directory / "resources")


def build(output):
    base = parse_story_document(BASE.read_text(encoding="utf-8"))
    gates = tuple(Item(f"Gate{i}", f"Gate {i}", "Required item", "Harbor") for i in range(1, 5))
    optional = tuple(Item(f"Extra{i}", f"Extra {i}", "Optional item", "Cellar",
                          keep_unreferenced=True) for i in range(5))
    decor = tuple(Item(f"Decor{i}", f"Decor {i}", "Room prop", "Cellar", "decoration")
                  for i in range(12))
    guard_story = replace(base,
        chapters=(*base.chapters, Chapter("Later", "Second chapter", "Another part")),
        scenes=(base.scenes[0], replace(base.scenes[1], chapter_id="Later")),
        items=(*base.items, *gates, *optional, *decor),
        puzzles=(replace(base.puzzles[0], requires=("Key", *(i.id for i in gates))),),
        placements=(Placement("Key", 355, 100),
                    *(Placement(item.id, x, 100) for item, x in zip(gates, (380, 405, 480, 510))),
                    *(Placement(item.id, 32 + index * 32, 80) for index, item in enumerate(optional))))
    export_story(guard_story, output / "guards")

    nodes = tuple(DialogueNode(f"Line{i}", "Conversation", "Keeper", f"Line {i}.",
                               f"Line{i+1}" if i < 17 else None) for i in range(18))
    nodes += (DialogueNode("Fifth", "Conversation", "Keeper", "Fifth choice selected."),)
    choices = tuple(DialogueChoice(f"Choice{i}", "Line17", f"Answer {i}.",
                                  "Fifth" if i == 4 else None) for i in range(5))
    choices += (DialogueChoice("Finish", "Fifth", "Finish.", None),)
    dialogue_story = replace(base, items=(), puzzles=(replace(base.puzzles[0], requires=()),),
        characters=(Character("Keeper", "Keeper", "A keeper", "Harbor"),),
        dialogues=(Dialogue("Conversation", "Harbor", "Line0"),),
        dialogue_nodes=nodes, dialogue_choices=choices)
    export_story(dialogue_story, output / "dialogue")


def replay_dialogue(game, project_path, output):
    project = parse_document(project_path.read_text(encoding="utf-8"))
    room = project.rooms[0]
    rule, = room.talk_rules
    stage, = rule.stages
    objects = {h.id: h for h in room.hotspots}
    root = [objects[c.object_id] for c in rule.choices]
    next_answer, = [objects[c.object_id] for c in stage.choices]
    # The former extra root row overlapped this stage marker by 12px,
    # allowing a root answer to masquerade as the next-stage evidence.
    if any(h.x < next_answer.x + next_answer.width and next_answer.x < h.x + h.width
           and h.y < next_answer.y + next_answer.height and next_answer.y < h.y + h.height
           for h in root):
        raise AssertionError("Expanded dialogue fixture requires independent stage marker regions")
    output.mkdir(parents=True, exist_ok=True)
    report = {"passed": False, "opening_lines": len(rule.opening_lines),
              "root_choices": len(root)}

    def click(x, y):
        _run(["xdotool", "mousemove", str(x), str(y), "sleep", "0.15", "click", "1"], timeout=5)

    def center(h):
        return 192 + 2*h.x + h.width, 184 + 2*h.y + h.height

    def visible(image, h):
        region = (192 + 2*h.x, 184 + 2*h.y,
                  192 + 2*(h.x+h.width), 184 + 2*(h.y+h.height))
        return (color_mask(image, region, (225, 80, 180), 15).histogram()[255] >= 50
                and color_mask(image, region, (255, 220, 75), 15).histogram()[255] >= 100)

    def wait(label, predicate, seconds=30):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Native interpreter exited during {label}")
            image = ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")
            image.save(output / f"scummvm-{label}.png")
            if predicate(image):
                return
            time.sleep(.25)
        raise RuntimeError(f"Native expanded dialogue did not reach {label}")

    with (output / "scummvm.log").open("w") as log:
        process = subprocess.Popen(["scummvm", f"--path={game.resolve()}", "tentacle"],
                                   stdout=log, stderr=subprocess.STDOUT,
                                   env={**os.environ, "SDL_AUDIODRIVER": "dummy"})
        try:
            wait("start", lambda f: close_rgb(f.getpixel((208,224)), (70,130,190), 10)
                 and not any(visible(f, h) for h in root), 60)
            time.sleep(3)
            click(330, 560)
            time.sleep(.3)
            click(*center(objects[rule.speaker_id]))
            wait("five-answers", lambda f: all(visible(f, h) for h in root), 180)
            click(330, 560)
            time.sleep(.3)
            click(*center(root[4]))
            wait("fifth-branch", lambda f: visible(f, next_answer)
                 and not any(visible(f, h) for h in root), 45)
            click(330,560)
            time.sleep(.3)
            click(*center(next_answer))
            wait("dismissed", lambda f: not visible(f, next_answer)
                 and not any(visible(f, h) for h in root))
            report.update(passed=True, fifth_branch=True, dismissed=True)
        finally:
            (output / "expanded-dialogue-report.json").write_text(json.dumps(report, indent=2)+"\n")
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "build":
        build(Path(sys.argv[2]))
    elif len(sys.argv) == 5 and sys.argv[1] == "dialogue":
        replay_dialogue(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        raise SystemExit("Usage: build OUTPUT | dialogue GAME PROJECT EVIDENCE")
