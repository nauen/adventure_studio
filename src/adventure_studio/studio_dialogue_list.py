"""Generate readable native dialogue choices from the authored text and palette."""
from math import ceil

ANSWER_WIDTH = 304
ANSWER_MARGIN = 17
ANSWER_LINE_HEIGHT = 10
ANSWER_VIEWPORT_HEIGHT = 144  # native 320×144 gameplay area above the verb panel


def answer_lines(text, width=ANSWER_WIDTH):
    try:
        from PIL import ImageFont
    except ImportError as exc:
        raise ValueError("Für die grafische Antwortliste Pillow installieren (Studio-Paket).") from exc
    font = ImageFont.load_default(size=9)
    available = width - ANSWER_MARGIN - 7
    lines = []
    line = ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if font.getlength(trial) <= available:
            line = trial
            continue
        if line:
            lines.append(line)
            line = ""
        for char in word:
            if font.getlength(line + char) > available:
                lines.append(line)
                line = ""
            line += char
    if line:
        lines.append(line)
    return tuple(lines)


def answer_height(text):
    return max(24, ceil((len(answer_lines(text)) * ANSWER_LINE_HEIGHT + 4) / 8) * 8)


def answer_pixels(text, width, height, palette, excluded=()):
    lines = answer_lines(text, width)
    from PIL import Image, ImageDraw, ImageFont
    if len(lines) * ANSWER_LINE_HEIGHT + 4 > height:
        raise ValueError("Antworttext passt nicht in die gewählte Bildhöhe.")
    candidates = [i for i in range(1, len(palette)) if i not in excluded]
    if not candidates:
        raise ValueError("Antwortliste benötigt sichtbare, nicht animierte Palettenfarben.")

    def nearest(rgb, available=candidates):
        return min(available, key=lambda i: sum((a-b)**2 for a,b in zip(palette[i], rgb)))

    background_rgb, text_rgb, accent_rgb = (34,43,53), (243,219,183), (225,174,107)
    base = nearest(background_rgb)
    foreground = nearest(text_rgb, [i for i in candidates if i != base] or candidates)
    if foreground == base:
        raise ValueError("Antwortliste benötigt zwei unterschiedliche Farben.")
    # P-mode glyph advances can exceed getlength() and clip text. Draw RGB
    # antialiasing and map blended shades to the existing room palette.
    image = Image.new("RGB", (width, height), palette[base])
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=9)
    y = (height - ANSWER_LINE_HEIGHT * len(lines)) // 2
    draw.text((6,y), ">", font=font, anchor="lt", fill=accent_rgb)
    for line in lines:
        if draw.textbbox((ANSWER_MARGIN,y), line, font=font, anchor="lt")[2] >= width:
            raise ValueError("Antwortzeile überschreitet die sichtbare Breite.")
        draw.text((ANSWER_MARGIN,y), line, font=font, anchor="lt", fill=text_rgb)
        y += ANSWER_LINE_HEIGHT
    samples = list(image.getdata())
    mapping = {rgb: nearest(rgb) for rgb in set(samples)}
    mapping[text_rgb] = foreground
    return bytes(mapping[rgb] for rgb in samples)


def direct_answer_ids(room):
    return {choice.object_id for rule in room.talk_rules if rule.direct_selection
            for stage in (rule, *rule.stages) for choice in stage.choices}


def render_room_answer(room, hotspot):
    excluded = {i for cycle in room.palette_cycles for i in range(cycle.first, cycle.last + 1)}
    picture = set(room.pixels) - excluded - {0}
    if len(picture) >= 2:
        excluded |= set(range(len(room.palette))) - picture
    return answer_pixels(hotspot.description, hotspot.width, hotspot.height, room.palette, excluded)
