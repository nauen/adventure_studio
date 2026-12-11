"""Compare the pinned imgremap GIF path to an independent first-frame decode."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

from adventure_studio.studio_indexed_palette import IndexedArtwork, read_indexed_artwork, swap_palette_slots
from test_studio_indexed_palette import COLORS, PHOTO


def run(imgremap, out):
    out.mkdir(parents=True, exist_ok=True)
    file = out / "first-frame.gif"
    picture = Image.frombytes("P", (PHOTO.width, PHOTO.height), PHOTO.indices)
    picture.putpalette([part for color in COLORS for part in color])
    other = Image.frombytes("P", picture.size, bytes(reversed(PHOTO.indices)))
    other.putpalette(picture.getpalette())
    picture.save(file, format="GIF", save_all=True, append_images=[other], optimize=False, duration=[40, 40])
    assert file.read_bytes().startswith(b"GIF89a")
    before = sha256(file.read_bytes()).hexdigest()
    with Image.open(file) as frames:
        assert frames.n_frames == 2 and frames.tobytes() == PHOTO.indices
        rgb = frames.getpalette()
        palette = tuple(tuple(rgb[i:i+3]) for i in range(0, len(rgb), 3))
        assert palette[:len(COLORS)] == COLORS
        expected = swap_palette_slots(IndexedArtwork(*frames.size, palette, frames.tobytes()), 1, 2)
    result = subprocess.run([imgremap, "-from", "1", "-to", "2", str(file)],
                             check=False, capture_output=True, text=True)
    (out / "imgremap.log").write_text(result.stdout + result.stderr)
    assert sha256(file.read_bytes()).hexdigest() == before
    summary = {"gif_sha256": before, "exit_code": result.returncode, "first_frame_only": True}
    bmp = file.with_suffix(".gif.map")
    if result.returncode == 0 and bmp.is_file():
        observed = read_indexed_artwork(bmp.read_bytes())
        summary.update({
            "bmp_sha256": sha256(bmp.read_bytes()).hexdigest(),
            "width_height_equal": observed.width == expected.width and observed.height == expected.height,
            "indices_equal": observed.indices == expected.indices,
            "palette_equal": observed.palette == expected.palette,
            "expected_first_four": expected.palette[:4],
            "native_first_four": observed.palette[:4],
            "exact_visible_colors": observed.preview().tobytes() == expected.preview().tobytes(),
        })
    (out / "gif-native-reference.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]))
