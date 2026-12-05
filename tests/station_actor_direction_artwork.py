"""Generate direction markers for a normal png import; never edit a game binary."""
from pathlib import Path

from PIL import Image

from adventure_studio.scumm_project import parse_document
from adventure_studio.studio_actors import add_costume_frame, set_costume_animation

COSTUME = "StationRobotCostume"
DIRECTION_COLOR = {"W": (255, 104, 0), "E": (180, 33, 248), "N": (255, 240, 36)}


def direction_frames(raw, output):
    costume = next(item for item in parse_document(raw).costumes if item.name == COSTUME)
    base = next(frame for frame in costume.frames if frame.id == "Pose0")
    pixels = [(*costume.palette[costume.palette_first+i], 255) if i else (0, 0, 0, 0)
              for i in base.pixels]
    # Place the witness inside the body, leaving the shape and foot anchor intact.
    body = (85, 195, 220, 255)
    candidates = [(x,y) for y in range(base.height-3) for x in range(base.width-3)
                  if all(pixels[(y+dy)*base.width+x+dx] == body
                         for dx in range(4) for dy in range(4))]
    if not candidates:
        raise AssertionError("Directional artwork needs a contiguous original body patch.")
    x, y = candidates[len(candidates)//2]
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for direction, color in DIRECTION_COLOR.items():
        image = Image.new("RGBA", (base.width, base.height))
        image.putdata(pixels)
        image.paste((*color, 255), (x, y, x+4, y+4))
        path = output / f"RobotFacing{direction}.png"
        image.save(path)
        yield direction, path


def model_only_direction_costume(raw, output):
    """Reuse the ordinary Studio import/bind functions for a rehearsal only."""
    for direction, path in direction_frames(raw, output):
        raw = add_costume_frame(raw, COSTUME, str(path), path.stem)
        for animation, index in (("init", 4), ("stand", 12)):
            raw = set_costume_animation(raw, COSTUME, animation, index, direction, path.stem, True)
    return raw
