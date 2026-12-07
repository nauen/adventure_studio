"""Play the exact accepted Professor download and its additional office reply."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image

from adventure_studio.scumm_dialogue_probe import close_rgb, run as play_professor


def run(browser, output):
    report = json.loads((browser / "browser-professor-ai-review.json").read_text())
    saved = browser / "professor-ai.studio.json"
    archive = browser / "adventure.zip"
    assert report["passed"] and sha256(saved.read_bytes()).hexdigest() == report["saved_sha256"]
    assert sha256(archive.read_bytes()).hexdigest() == report["archive_sha256"]
    game = output / "game"
    game.mkdir(parents=True)
    with ZipFile(archive) as bundle:
        for name in ("tentacle.000", "tentacle.001", "game-goal.json", "story.json", "project.json"):
            (game / name).write_bytes(bundle.read(name))
    assert {name: sha256((game / name).read_bytes()).hexdigest()
            for name in ("tentacle.000", "tentacle.001")} == report["linked_sha256"]
    result = play_professor(game, output / "office-and-endings", professor=True,
                            bound_actor_rgb=(195, 40, 45), bound_actor_region=(192, 184, 832, 472),
                            professor_office_choice_label="Wie komme ich ins Labor?")
    assert result["passed"] and result["ai_answer_blocked_without_notebook"]
    assert result["ai_office_answer_pixels_with_notebook"] >= 40
    assert result["native_question_and_distinct_reply_visible"] and result["hint_selected_notebook_preserved"]
    assert result["uninterrupted_ending_exit_code"] == result["loaded_ending_exit_code"] == 0
    background_pixels = None
    if report.get("reviewed_background"):
        # Native Xvfb bounds of authored (16,8)-(48,40), away from the NPC,
        # room marker, inventory and verb bar. Compare with RGB565 tolerance.
        box = (224, 200, 288, 264)
        with Image.open(output / "office-and-endings" / "scummvm-professor-notebook-ready.png") as screen:
            rgb = screen.convert("RGB")
            tone = (25, 29, 68)
            background_pixels = sum(close_rgb(pixel, tone, 7) for pixel in rgb.crop(box).getdata())
            assert background_pixels >= 3900, background_pixels
            for adjacent in ((222, 230), (290, 230), (250, 198), (250, 266)):
                assert not close_rgb(rgb.getpixel(adjacent), tone, 7), adjacent
    (output / "native-professor-ai-review.json").write_text(json.dumps({
        **report, "new_answer_id": result["ai_office_answer_id"],
        "new_answer_pixels": result["ai_office_answer_pixels_with_notebook"],
        "both_endings_passed": True, "notebook_preserved": True,
        **({"reviewed_background_pixels": background_pixels} if background_pixels is not None else {}),
    }, indent=2) + "\n")


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
