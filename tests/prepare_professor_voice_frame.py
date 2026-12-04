"""Make the visible open-mouth test frame from the accepted Assistant costume."""

from hashlib import sha256
from pathlib import Path
import sys

from PIL import Image, ImageDraw


SOURCE_SIZE = (32,48)
SKIN = (215,164,120,255)
HAIR = (65,53,49,255)
MOUTH = (13,16,18,17)  # inclusive artwork pixels, clear of the collar
EXPECTED_CHANGED = 12


def run(source: Path, target: Path) -> dict:
    with Image.open(source) as source_image:
        image = source_image.convert("RGBA")
    if image.size != SOURCE_SIZE or not all(
        image.getpixel((x,y)) == SKIN for y in range(MOUTH[1],MOUTH[3]+1) for x in range(MOUTH[0],MOUTH[2]+1)
    ):
        raise ValueError("The accepted Assistant costume or its mouth location changed.")
    if HAIR not in set(image.getdata()):
        raise ValueError("The new frame must not introduce a palette color.")
    original = image.tobytes()
    ImageDraw.Draw(image).rectangle(MOUTH, fill=HAIR)
    after = image.tobytes()
    changed = sum(original[i:i+4] != after[i:i+4] for i in range(0,len(original),4))
    if changed != EXPECTED_CHANGED:
        raise AssertionError(f"Only the existing mouth pixels should change, found {changed}.")
    image.save(target, format="PNG")
    return {"size": image.size, "changed_pixels": changed, "sha256": sha256(target.read_bytes()).hexdigest()}


if __name__ == "__main__":
    print(run(Path(sys.argv[1]),Path(sys.argv[2])))
