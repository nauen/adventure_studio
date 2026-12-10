"""Measure non-background pixels in a stable native caption region."""
from PIL import ImageChops


def glyph_ink(initial, shown, region):
    delta = ImageChops.difference(initial.crop(region), shown.crop(region))
    mask = delta.convert("L").point(lambda v: 255 if v > 32 else 0)
    rows = [y + region[1] for y in range(mask.height)
            if mask.crop((0, y, mask.width, y + 1)).histogram()[255] >= 8]
    starts = [y for i, y in enumerate(rows) if i == 0 or y - rows[i - 1] > 4]
    box = mask.getbbox()
    return {"pixels": mask.histogram()[255], "line_starts": starts,
            "right": box[2] + region[0] if box else region[0]}
