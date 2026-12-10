"""Research only: stock v6 places NPC/player text without rewriting later defaults."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch
from zipfile import ZipFile

from PIL import Image, ImageGrab

from adventure_studio import scumm_room_notice
from adventure_studio.scumm_speech_placement import SpeechPlacement, positioned_speech_commands
from adventure_studio.scumm_station_probe import PANELS, run as play_station
from adventure_studio.studio_export import export_native_project
from adventure_studio.studio_project import parse_studio_project
from adventure_studio.studio_sequences import append_sequence_step
from examples.build_station import EXAMPLE, author_project
from replay_station_authored_animation_marker import click
from replay_station_cue_capture import VERBS

LABEL, TEXT = "POSITIONED SPEECH SOURCE WITNESS", "RELAY READY"
ROOM, PANEL, NPC = "Service", "StatusPanel", "SpeakerTechnician"
HEAD = (330, 186, 536, 216)
NPC_INK = (65, 129, 189)
PLAYER_INK = (230, 80, 180)
NPC_POINT = SpeechPlacement(160, 78, "center")
PLAYER_POINT = SpeechPlacement(160, 113, "left")


def source():
    literal = f'"{TEXT}"'
    return (
        *positioned_speech_commands(NPC_POINT, NPC, literal), "breakXTimes(15);",
        *positioned_speech_commands(PLAYER_POINT, None, literal), "breakXTimes(15);",
        f"actorSay({NPC},{literal});", "waitForMessage();",
    )


def replay(folder, process):
    def screenshot():
        assert process.poll() is None
        return ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).convert("RGB")

    def move_away():
        subprocess.run(["xdotool", "mousemove", "10", "10"], check=True, timeout=5)

    def press(verb):
        click(VERBS[verb])
        click(PANELS["status"][2])
        move_away()

    def await_frame(label, test):
        until = time.monotonic() + 14
        while time.monotonic() < until:
            seen = screenshot()
            if value := test(seen):
                seen.save(folder / (label + ".png"))
                return value
            time.sleep(.045)
        seen.save(folder / (label + "-missing.png"))
        raise AssertionError(label)

    def bounds(frame, base, box, color=NPC_INK):
        image = frame.crop(box)
        background = base.crop(box)
        mask = Image.new("L",image.size)
        mask.putdata([255 if before != after and max(abs(a - b) for a, b in zip(after, color)) <= 10 else 0
                      for before, after in zip(background.getdata(), image.getdata())])
        if mask.histogram()[255] < 60:
            return None
        x1, y1, x2, y2 = mask.getbbox()
        return [x1 + box[0], y1 + box[1], x2 + box[0], y2 + box[1]]

    def region(point):
        y = 184 + 2 * point.y
        return (340, y - 4, 755, y + 34)

    move_away()
    time.sleep(.2)
    baseline = screenshot()
    press("Close")
    first = await_frame("normal-before", lambda frame: bounds(frame, baseline, HEAD))
    clean, = await_frame("normal-cleared", lambda frame: [frame] if bounds(frame, baseline, HEAD) is None else None)
    press("Open")
    fixed_npc = await_frame("fixed-npc", lambda frame: bounds(frame, clean, region(NPC_POINT)))
    fixed_player = await_frame("fixed-player", lambda frame: bounds(frame, clean, region(PLAYER_POINT), PLAYER_INK))
    final = await_frame("normal-after", lambda frame: bounds(frame, clean, HEAD))
    anchor = 192 + 2 * NPC_POINT.x
    assert fixed_npc[0] < anchor - 15 and fixed_npc[2] > anchor + 15, fixed_npc
    assert abs(fixed_player[0] - anchor) < 10, fixed_player
    assert first == final, (first, final)
    return {"npc": fixed_npc, "player": fixed_player, "restored_npc_default": first}


def run(upstream, output):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        story, raw = parse_studio_project(author_project(EXAMPLE.read_text(), Path(work)))
    raw = append_sequence_step(raw, ROOM, PANEL, "Close", "Gesprochene Zeile",
                               NPC, None, None, None, subtitle=TEXT)
    raw = append_sequence_step(raw, ROOM, PANEL, "Open", scumm_room_notice.ROOM_NOTICE_KIND,
                               None, None, None, None, subtitle=LABEL)
    original = scumm_room_notice.emit_room_notice

    def replacement(step, indent, *args, **kwargs):
        if step.text != LABEL:
            return original(step, indent, *args, **kwargs)
        script = "\n".join(source()) + "\n"
        (output / "native-positioned-speech.scummc.txt").write_text(script)
        return "".join(indent + line + "\n" for line in script.splitlines())

    with patch.object(scumm_room_notice, "emit_room_notice", replacement):
        archive = export_native_project(raw, upstream, output / "positioned-speech.zip", story_raw=story)
    replay_archive(archive, output)


def replay_archive(archive, output):
    output.mkdir(parents=True, exist_ok=True)
    game = output / "game"
    game.mkdir(exist_ok=True)
    with ZipFile(archive) as linked:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "project.json", "story.json"):
            (game / name).write_bytes(linked.read(name))
    observed = play_station(game, output / "stock", game / "project.json",
                            service_check_only=True, service_observer=replay)
    assert observed["service_check_passed"]
    (output / "stock-v6-positioned-speech.json").write_text(json.dumps({
        "ordinary_studio_author_path": False,
        "audio_or_mouth_marking_proof": False,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(),
        **observed["service_observation"],
    }, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "--replay":
        replay_archive(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    else:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
