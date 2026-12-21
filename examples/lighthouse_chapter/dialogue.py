"""The harbor conversation uses a readable list of direct answers."""
from PIL import Image, ImageDraw, ImageFont


def answer_image(text, width, height):
    image = Image.new("RGB", (width, height), "#222b35")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=9)
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).lstrip()
        if font.getlength(trial) <= width - 24:
            lines[-1] = trial
        else:
            lines.append(word)
    if len(lines) > 2 or any(font.getlength(line) > width - 24 for line in lines):
        raise ValueError(f"Harbor answer is too long for two readable rows: {text}")
    y = (height - 10*len(lines))//2
    draw.text((6, y), ">", font=font, anchor="lt", fill="#e1ae6b")
    for line in lines:
        draw.text((17, y), line, font=font, anchor="lt", fill="#f3dbb7")
        y += 10
    return image

